#!/usr/bin/env python3
"""§14.152 full-60 three-arm evaluation of the §14.151 runtime.

C = §14.151 old16 results (reused) + new remaining-44 runs on unchanged
§14.151 runtime; B = §14.149 dual-target full60; A = §14.141 formal main
full60.  Read-only over existing traces; truth always from samples_60.json.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXP = ROOT / "sft_data" / "deep_dual_investigation_14152_20261219"
EXP151 = ROOT / "sft_data" / "deep_dual_investigation_14151_20261219"
EXP149 = ROOT / "sft_data" / "deep_dual_investigation_14149_20261219"
MAIN60 = ROOT / "sft_data" / "deep_review_independent_synthesis_14141_20261215" / "full60"
S60 = ROOT / "sft_data" / "deep_review_delivery_14138_20261215" / "samples_60.json"
S16 = EXP151 / "samples_16.json"
NECESSITY_FIRSTCALL = ROOT / "sft_data" / "offline_analysis_14148_20261218" / "analysis" / "first_call_analysis.json"
OUT = EXP / "analysis"
COMBINED = EXP / "combined_60"

EXPECTED_C_PROMPTS = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "59b81f8413427d85",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "c6eb36c8f4bd0971",
    "verdict_schema_line": "57f93864bcf8f928",
}
EXPECTED_C_ARTIFACTS = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "59b81f8413427d85",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "c6eb36c8f4bd0971",
    "verdict_schema_line": "57f93864bcf8f928",
    "deep_user_request_before": "0b467349a8676bec",
    "deep_user_request_after": "1beb437b0d5975e9",
    "fast_user_request": "0b467349a8676bec",
    "finish_investigation_structure": "00db8f18bbbb2d28",
    "finish_investigation_guidance": "d21cecb7eff9080a",
}
EXPECTED_B_PROMPTS = {
    "before_deep_prompt": "8270f418371e3fea",
    "investigation_system_prompt": "141d23d8da350928",
    "formal_verdict_system_prompt": "2ceea5e43b445c2e",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "a04bceeb22bd0362",
    "verdict_schema_line": "57f93864bcf8f928",
}


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


base = _load("analyze_deep_phased_14146", "scripts/analyze_deep_phased_14146.py")
a149 = _load("analyze_deep_dual_14149", "scripts/analyze_deep_dual_14149.py")
a151 = _load("analyze_deep_dual_151", "scripts/analyze_deep_dual_151.py")
s150 = a151.s150
_AUDIT = a151._AUDIT
old = a151.old

STRUCTURE_TERM_RE = re.compile(
    r"(水印|watermark|logo|文字|text|时间戳|timestamp|边框|border|"
    r"倒影|反射|reflection|自然边缘|natural\s+edge|自然阴影|阴影|shadow|"
    r"轮廓|outline)", re.I)


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha16(text: str) -> str:
    import hashlib
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def mean(vals) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(statistics.mean(v), 4) if v else None


def median(vals) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(statistics.median(v), 4) if v else None


def p95(vals) -> Optional[float]:
    import numpy as np
    v = [float(x) for x in vals if x is not None]
    return round(float(np.percentile(v, 95)), 4) if v else None


def rate(n: int, d: int) -> Optional[float]:
    return round(n / d, 4) if d else None


# ---------------------------------------------------------------------------
# Loading / provenance
# ---------------------------------------------------------------------------

def load_all():
    samples60 = load_json(S60)["samples"]
    smap = {x["sample_id"]: x for x in samples60}
    ids60 = [x["sample_id"] for x in samples60]
    s16_ids = {x["sample_id"] for x in load_json(S16)["samples"]}
    old16_ids = [sid for sid in ids60 if sid in s16_ids]
    rest44_ids = [sid for sid in ids60 if sid not in s16_ids]
    assert len(old16_ids) == 16 and len(rest44_ids) == 44

    c16_recs = load_json(EXP151 / "records.json")
    c44_path = EXP / "records_44.json"
    if c44_path.exists():
        c44_recs = load_json(c44_path)
    else:
        c44_recs = []
        for b in (1, 2):
            p = EXP / "runs" / f"batch{b}" / "records.json"
            if p.exists():
                c44_recs.extend(load_json(p))
    c_map = {r["sample_id"]: r for r in c16_recs + c44_recs}
    b_recs = load_json(EXP149 / "combined_60" / "records_60.json")
    b_map = {r["sample_id"]: r for r in b_recs}
    a_recs = []
    for b in ("batch1", "batch2"):
        a_recs.extend(load_json(MAIN60 / b / "records.json"))
    a_map = {r["sample_id"]: r for r in a_recs}

    c_combined = [c_map[sid] for sid in ids60 if sid in c_map]
    b_combined = [b_map[sid] for sid in ids60 if sid in b_map]
    a_combined = [a_map[sid] for sid in ids60 if sid in a_map]
    c_batch_map = {}
    for b in (1, 2):
        p = EXP / "runs" / f"batch{b}" / "records.json"
        if p.exists():
            for r in load_json(p):
                c_batch_map[r["sample_id"]] = f"batch{b}"

    return {
        "samples60": samples60, "smap": smap, "ids60": ids60,
        "old16_ids": old16_ids, "rest44_ids": rest44_ids,
        "c_map": c_map, "b_map": b_map, "a_map": a_map,
        "c_combined": c_combined, "b_combined": b_combined,
        "a_combined": a_combined,
        "c16_recs": c16_recs, "c44_recs": c44_recs,
        "c_batch_map": c_batch_map,
        "coverage": {
            "n_samples60": len(samples60),
            "n_old16": len(old16_ids), "n_rest44": len(rest44_ids),
            "n_c16": len(c16_recs), "n_c44": len(c44_recs),
            "n_c_records": len(c_map), "n_b_records": len(b_map),
            "n_a_records": len(a_map),
            "missing_c": sorted(set(ids60) - set(c_map)),
            "missing_b": sorted(set(ids60) - set(b_map)),
            "missing_a": sorted(set(ids60) - set(a_map)),
            "extra_c": sorted(set(c_map) - set(smap)),
            "extra_b": sorted(set(b_map) - set(smap)),
            "extra_a": sorted(set(a_map) - set(smap)),
        },
    }


def _trace_prompt_hashes(trace: dict) -> dict:
    md = trace.get("metadata") or {}
    sp = md.get("system_prompt") or {}
    req = a149._extract_user_request_text(trace)
    return {
        "trace_system_prompt_sha16": sp.get("sha256"),
        "trace_system_prompt_chars": sp.get("chars"),
        "trace_user_request_sha16": sha16(req) if req is not None else None,
    }


def verify_provenance(data):
    out = {"arms": {}, "batches": {}, "warnings": []}
    # C prompt artifacts across 60
    c_art_mismatch = []
    for rec in data["c_combined"]:
        arts = ((rec.get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for k, exp in EXPECTED_C_ARTIFACTS.items():
            got = (arts.get(k) or {}).get("sha16")
            if got != exp:
                c_art_mismatch.append({"sample_id": rec.get("sample_id"),
                                       "key": k, "expected": exp, "got": got})
    out["arms"]["A"] = {}
    out["arms"]["B"] = {}
    out["arms"]["C"] = {
        "expected_prompt_artifacts": EXPECTED_C_ARTIFACTS,
        "artifact_mismatches": c_art_mismatch[:20],
        "n_artifact_mismatches": len(c_art_mismatch),
        "n_old16_reused": len(data["c16_recs"]),
        "n_rest44_new": len(data["c44_recs"]),
    }
    if c_art_mismatch:
        out["warnings"].append(f"C prompt artifact mismatches: {len(c_art_mismatch)}")
    # B prompt comparison files from 14149 batches
    for b in ("batch1", "batch2"):
        rdir = EXP149 / "runs" / b
        pc_path = rdir / "prompt_comparison.json"
        item = {"dir": str(rdir.relative_to(ROOT)) if str(rdir).startswith(str(ROOT)) else str(rdir)}
        if pc_path.exists():
            pc = load_json(pc_path)
            got = {k: (v.get("sha16"), v.get("chars"), v.get("tokens"))
                   for k, v in (pc.get("items") or {}).items()}
            item["prompt_hashes"] = got
            mism = [{"key": k, "expected": v, "got": got.get(k)}
                    for k, v in EXPECTED_B_PROMPTS.items()
                    if k not in got or got[k][0] != v]
            item["prompt_mismatches"] = mism
            if mism:
                out["warnings"].append(f"B {b} prompt mismatch: {mism}")
        out["batches"][f"B_{b}"] = item
    # C new44 batch prompt comparison + run meta
    for b in (1, 2):
        rdir = EXP / "runs" / f"batch{b}"
        item = {"dir": str(rdir.relative_to(ROOT)) if str(rdir).startswith(str(ROOT)) else str(rdir)}
        pc_path = rdir / "prompt_comparison.json"
        if pc_path.exists():
            pc = load_json(pc_path)
            got = {k: (v.get("sha16"), v.get("chars"), v.get("tokens"))
                   for k, v in (pc.get("items") or {}).items()}
            item["prompt_hashes"] = got
            mism = [{"key": k, "expected": v, "got": got.get(k)}
                    for k, v in EXPECTED_C_PROMPTS.items()
                    if k not in got or got[k][0] != v]
            item["prompt_mismatches"] = mism
            if mism:
                out["warnings"].append(f"C batch{b} prompt mismatch: {mism}")
        rm_path = rdir / "run_meta.json"
        if rm_path.exists():
            rm = load_json(rm_path)
            item["run_meta"] = {k: rm.get(k) for k in (
                "started_at", "finished_at", "n", "failed", "arm", "model",
                "model_revision", "cache_dir", "separated_phases", "last_check",
                "candidate_exclusion", "turn_budget", "max_new_tokens",
                "decoding", "inference_mode", "dtype", "environment")
                if k in rm}
        out["batches"][f"C_batch{b}"] = item
    root_meta = EXP / "run_meta.json"
    if root_meta.exists():
        rm = load_json(root_meta)
        out["wrapper_run_meta"] = {
            k: rm.get(k) for k in ("schema", "started_at", "finished_at", "status",
                                   "updated_at", "n_records_44", "failures_total",
                                   "environment_start", "environment_end")
            if k in rm}
        for b in (1, 2):
            binfo = (rm.get("batches") or {}).get(f"batch{b}") or {}
            out["batches"].setdefault(f"C_batch{b}", {})["validation"] = {
                k: binfo.get(k) for k in (
                    "ok", "errors", "n_records", "n_failures", "trace_count",
                    "started_at", "finished_at", "elapsed_s", "returncode")
                if k in binfo}
            out["batches"][f"C_batch{b}"]["environment_before"] = binfo.get(
                "environment_before")
            out["batches"][f"C_batch{b}"]["environment_after"] = binfo.get(
                "environment_after")
    # Trace user request hashes + prompt artifact coverage per arm
    for arm, recs in (("A", data["a_combined"]), ("B", data["b_combined"]),
                      ("C", data["c_combined"])):
        hashes = Counter()
        sp_hashes = Counter()
        missing_trace = []
        for rec in recs:
            tp = rec.get("trace_path")
            p = (ROOT / tp) if tp and not str(tp).startswith("/") else Path(tp or "")
            if not tp or not p.exists():
                missing_trace.append(rec.get("sample_id"))
                continue
            try:
                tr = load_json(p)
            except Exception:
                missing_trace.append(rec.get("sample_id"))
                continue
            info = _trace_prompt_hashes(tr)
            hashes[info["trace_user_request_sha16"]] += 1
            sp_hashes[info["trace_system_prompt_sha16"]] += 1
        out["arms"][arm]["trace_user_request_sha16_counts"] = dict(hashes)
        out["arms"][arm]["trace_system_prompt_sha16_counts"] = dict(sp_hashes)
        out["arms"][arm]["missing_trace_samples"] = missing_trace
        if missing_trace:
            out["warnings"].append(f"{arm} missing trace samples: {missing_trace[:5]}")
    return out


# ---------------------------------------------------------------------------
# Row enrichment
# ---------------------------------------------------------------------------

def _first_turn_raw(trace: dict, trs: List[dict]) -> Optional[str]:
    if trs:
        raw_turns = old._raw_turns_with_actions(trace, trs)
        for t in raw_turns:
            if t.get("action_type") == "expert_call" and t.get("raw_output"):
                return t.get("raw_output")
    calls = ((trace.get("metadata") or {}).get("model_calls") or [])
    for c in calls:
        raw = c.get("raw_output") or ""
        if "<planning>" in raw or "<call_" in raw:
            return raw
    return None


def _final_raw_output(trace: dict, trs: List[dict], rec: dict) -> str:
    if trs:
        raw_turns = old._raw_turns_with_actions(trace, trs)
        formals = [t for t in raw_turns
                   if t.get("action_type") in ("formal_verdict", "verdict")]
        if formals and formals[-1].get("raw_output"):
            return formals[-1].get("raw_output") or ""
    calls = ((trace.get("metadata") or {}).get("model_calls") or [])
    valid = [c for c in calls if c.get("valid") is not False]
    with_v = [c for c in valid
              if ("<verdict>" in (c.get("raw_output") or "") or
                  '"verdict"' in (c.get("raw_output") or ""))]
    if with_v:
        return with_v[-1].get("raw_output") or ""
    if valid:
        return valid[-1].get("raw_output") or ""
    return "\n".join(str(rec.get(k) or "") for k in ("reasoning", "report"))


def _planning_fields_for_row(trace: dict, trs: List[dict]) -> dict:
    raw = _first_turn_raw(trace, trs) or ""
    fields = s150.parse_planning_fields(raw)
    anomalies = s150.classify_anomalies(fields.get("Suspected Anomalies"))
    region = s150.classify_suspected_region(fields.get("Suspected Region"))
    visual = fields.get("Visual Observation") or ""
    visual_info = s150.classify_anomalies(visual)
    return {
        "fields": fields,
        "first_raw": raw,
        "region": region,
        "anomalies": anomalies,
        "visual_info": visual_info,
        "specific_local_suspicion": bool(anomalies.get("kind") == "concrete"),
        "any_visual_suspicion": bool(visual_info.get("kind") == "concrete"),
        "fields_available": bool(fields),
    }


_POS_EXCLUSION_RE = re.compile(
    r"(?:符合|构成|作为|属于)[^。；;\n]{0,12}"
    r"(?:具体同区反证|非内容结构|非目标结构|可解释)"
    r"|(?:可|可以|应|予以|因此)[^。；;\n]{0,10}排除"
    r"|排除该|可排除|被排除|excluded|explainable|can explain|"
    r"explains? (?:the|this|that)|visible structures? that can explain|"
    r"(?:水印|watermark|logo|文字|text)[^。；;\n]{0,30}"
    r"(?:是|为|属于)[^。；;\n]{0,20}"
    r"(?:标识|标志|非内容结构|非目标结构|AI\s*生成工具|而非局部编辑|"
    r"不是局部编辑|非局部编辑|generator|not local edit)"
    r"|(?:水印|watermark|logo|文字|text)[^。；;\n]{0,24}"
    r"(?:不是|并非|而非|not)[^。；;\n]{0,16}(?:局部)?(?:编辑)?证据",
    re.I)
_NEG_EXPLAIN_RE = re.compile(
    r"(?:无|没有|未被|未|不存在|缺乏|无法|不能|并非|不是|否定|"
    r"not|no|without)[^。；;\n]{0,28}"
    r"(?:具体|自然|原图)?(?:结构|水印|文字|边界|logo)[^。；;\n]{0,16}"
    r"(?:能解释|解释|作为.*证据|解释其)", re.I)
_NEG_EXPLAIN_BEFORE_RE = re.compile(
    r"(?:未被|无|没有|未|不能|无法|并非|不存在|缺乏)[^。；;\n]{0,20}$", re.I)
STRUCT_EXCL_TERM_RE = re.compile(
    r"(水印|watermark|logo|文字|text|时间戳|timestamp|边框|border|"
    r"倒影|反射|reflection|自然边缘|natural\s+edge|自然阴影|阴影|shadow|"
    r"轮廓|outline)", re.I)


_STRUCT_POSITIVE_CLAIM_RE = re.compile(
    r"(?:水印|watermark|logo|文字|text|时间戳|边框|反射|reflection|阴影|shadow|"
    r"自然边缘|natural\s+edge|轮廓|outline)[^。；;\n]{0,80}"
    r"(?:支持局部|支持编辑|支持篡改|局部编辑|局部篡改|后期添加|不一致|"
    r"不自然|高响应|异常|Tampered|support)", re.I)
_ABSENT_STRUCTURE_RE = re.compile(
    r"(?:无|没有|未见|未发现|未被|不存在|缺乏|不能|无法)"
    r"(?:任何|具体|可见|明显|可见的|真实的)?(?:的)?\s*"
    r"(?:水印|watermark|logo|文字|text|时间戳|边框|反射|reflection|阴影|shadow|"
    r"自然边缘|natural\s+edge|轮廓|outline|非内容结构|自然结构)", re.I)


def _is_negated_structure_claim(cl: str) -> bool:
    """True when a clause rejects/negates non-target structures as evidence
    (e.g. '无可见水印', '无具体结构能解释'), without misreading words such as
    '无人机' or '缺乏真实接触阴影是编辑迹象' as negation."""
    if _NEG_EXPLAIN_RE.search(cl):
        return True
    if _ABSENT_STRUCTURE_RE.search(cl):
        return True
    return False


def _clauses(text: str) -> List[str]:
    t = (text or "").replace("\\n", "\n").replace('\\"', '"')
    return [s.strip() for s in re.split(r"[。！？!?；;\n]+|(?<=\.)\s+", t)
            if s.strip()]


def _structure_positive_claim(text: str) -> List[str]:
    """Clauses positively citing a non-target structure term as edit evidence
    (excluding negated mentions such as '无可见水印')."""
    out = []
    for cl in _clauses(text):
        if not STRUCTURE_TERM_RE.search(cl):
            continue
        if _is_negated_structure_claim(cl):
            continue
        if _STRUCT_POSITIVE_CLAIM_RE.search(cl):
            out.append(cl)
    return out


def _has_positive_exclusion_14152(text: str) -> bool:
    for cl in _clauses(text):
        if not STRUCT_EXCL_TERM_RE.search(cl):
            continue
        if not _POS_EXCLUSION_RE.search(cl):
            continue
        # Reject clauses whose exclusion/explanation is negated (e.g. "无具体结构能解释").
        if _NEG_EXPLAIN_RE.search(cl):
            continue
        pos = _POS_EXCLUSION_RE.search(cl)
        before = cl[max(0, pos.start() - 24):pos.start()]
        if _NEG_EXPLAIN_BEFORE_RE.search(before):
            continue
        return True
    return False


def _excluded_by_structure_14152(c: dict, clean_text: str) -> bool:
    text = clean_text or ""
    seg_text = " ".join(x for x in (c.get("discussion_segments_raw") or [])
                        if isinstance(x, str))
    # Candidate's own discussion segment/exclusion takes precedence.
    if _has_positive_exclusion_14152(seg_text):
        return True
    if not _has_positive_exclusion_14152(text):
        return False
    cid = c.get("candidate_id")
    bbox = c.get("bbox_normalized_1000")
    # Check positive exclusion clauses with candidate id/bbox in nearby text.
    clauses = _clauses(text)
    for i, cl in enumerate(clauses):
        if not STRUCT_EXCL_TERM_RE.search(cl):
            continue
        if not _POS_EXCLUSION_RE.search(cl) or _NEG_EXPLAIN_RE.search(cl):
            continue
        pos = _POS_EXCLUSION_RE.search(cl)
        if _NEG_EXPLAIN_BEFORE_RE.search(cl[max(0, pos.start() - 24):pos.start()]):
            continue
        window = " ".join(clauses[max(0, i - 2):i + 3])
        if cid and re.search(
                rf"(?<![A-Za-z0-9]){re.escape(str(cid))}(?![A-Za-z0-9])", window):
            return True
        if isinstance(bbox, list) and len(bbox) == 4:
            pat = r"\[\s*" + r"\s*,\s*".join(str(int(v)) for v in bbox) + r"\s*\]"
            if re.search(pat, window):
                return True
    return False


def _classify_rejection_14152(c: dict, clean_text: str) -> str:
    seg_text = " ".join(x for x in (c.get("discussion_segments_raw") or [])
                        if isinstance(x, str))
    if not seg_text and not c.get("referenced_in_final_text"):
        return "not_discussed"
    if _excluded_by_structure_14152(c, clean_text):
        return "concrete_same_region_counterevidence"
    text = (seg_text + " " + (clean_text or "")).strip()
    if a151._NATURAL_RE.search(seg_text) or a151._NATURAL_RE.search(
            clean_text or "") or (c.get("generic_visual_terms_found_heuristic") or []):
        return "natural_or_no_visible_trace_only"
    return "other_or_unclear"


def _rejection_class_split(c: dict, clean_text: str) -> str:
    cls = a151._classify_strong_rejection(c, clean_text)
    if cls == "other_or_unclear":
        segs = c.get("discussion_segments_raw") or []
        if not any(isinstance(s, str) and s.strip() for s in segs) and not c.get(
                "referenced_in_final_text"):
            return "not_discussed"
    return cls


def enrich_row_14152(rec: dict, sample: dict, arm: str, source_group: str,
                     batch_label: Optional[str] = None) -> dict:
    if arm == "A":
        row = a149.enrich_main_row(rec, sample, source_group)
    else:
        row = a149.enrich_dual_row(rec, sample, source_group)
    trace_path = rec.get("trace_path")
    trace = base.load_trace(rec) if trace_path else {}
    trs = (rec.get("phase_turn_records")
           or (rec.get("phase_protocol") or {}).get("turn_records") or [])
    if arm in ("B", "C"):
        row = s150.augment_15150(rec, row, arm)
    # Ensure common outcome fields
    verdict = row.get("verdict")
    local = row.get("local_manipulation") or "Uncertain"
    label = sample.get("label")
    edited = bool(sample.get("mask_path"))
    local_truth = "Tampered" if edited else "Not tampered"
    row.update({
        "arm_14152": arm,
        "source_group_14152": source_group,
        "batch_14152": batch_label,
        "sample_id": sample["sample_id"],
        "dataset": sample.get("dataset"),
        "group": sample.get("group"),
        "class": sample.get("class"),
        "label": sample.get("label"),
        "local_truth": local_truth,
        "edited": edited,
        "mask_path": sample.get("mask_path"),
        "verdict": verdict,
        "local_manipulation": local,
        "overall_correct": bool(verdict == label),
        "local_correct": bool(local == local_truth),
        "both_correct": bool(verdict == label and local == local_truth),
        "overall_outcome": (
            "abstain" if verdict == "Uncertain" else
            ("correct" if verdict == label else "wrong")),
        "local_outcome": (
            "abstain" if local == "Uncertain" else
            ("correct" if local == local_truth else "wrong")),
        "overall_abstain": verdict == "Uncertain",
        "real_fp": bool(label == "Real" and verdict == "Fake"),
    })
    # Planning parsed fields on first turn (trace-based, all arms)
    pl = _planning_fields_for_row(trace, trs)
    row["first_planning_fields_14152"] = pl["fields"]
    row["first_turn_raw_14152"] = pl["first_raw"]
    row["first_region_info_14152"] = pl["region"]
    row["first_anomalies_info_14152"] = pl["anomalies"]
    row["first_visual_info_14152"] = pl["visual_info"]
    row["first_specific_local_suspicion_14152"] = pl["specific_local_suspicion"]
    row["first_any_visual_suspicion_14152"] = pl["any_visual_suspicion"]
    row["first_planning_fields_available_14152"] = pl["fields_available"]
    # Outcome / action flags
    order = list(row.get("executed_order") or [])
    probe_called = ("probe" in order) or bool(row.get("probe_score") is not None)
    local_called = any(t in order for t in ("trufor", "pim"))
    row["probe_called_14152"] = probe_called
    row["local_expert_called_14152"] = local_called
    row["no_probe_overall_abstain_14152"] = bool(
        not probe_called and verdict == "Uncertain")
    row["no_local_expert_local_abstain_14152"] = bool(
        not local_called and local == "Uncertain")
    row["pim_first_call_14152"] = bool(
        (row.get("first_tool") == "pim") or (order and order[0] == "pim"))
    # LAST CHECK / stop / first verdict fields (B/C separated phase only)
    phased = arm in ("B", "C")
    row["phased_available_14152"] = phased
    if phased:
        row["last_check_returns_14152"] = int(
            row.get("last_check_returns_to_investigation") or 0)
        row["last_check_rewrite_only_14152"] = int(
            row.get("last_check_rewrite_only") or 0)
        row["active_retests_14152"] = int(
            row.get("investigation_stage_autonomous_retests") or 0)
        row["post_lc_retests_14152"] = int(
            row.get("post_last_check_retests") or 0)
        row["first_finish_returned_14152"] = bool(
            int(row.get("finish_count") or 0) > 0 and
            int(row.get("last_check_returns_to_investigation") or 0) > 0)
        row["first_finish_measured_tools_count_14152"] = row.get(
            "initial_finish_measured_tools_count")
        fv_turn = row.get("first_verdict_turn")
        trs_for_pre = (rec.get("phase_turn_records")
                       or (rec.get("phase_protocol") or {}).get(
                           "turn_records") or [])
        pre_calls = [
            t for t in trs_for_pre
            if t.get("action_type") == "expert_call"
            and t.get("tool") in ("probe", "trufor", "pim")
            and t.get("call_outcome", "measured") != "duplicate_skipped"
            and (fv_turn is None or t.get("turn") is None
                 or int(t["turn"]) < int(fv_turn))]
        row["pre_first_formal_calls_count_14152"] = len(pre_calls)
        row["pre_first_formal_call_tools_14152"] = [
            t.get("tool") for t in pre_calls]
        row["first_verdict_both_measured_14152"] = row.get(
            "first_verdict_both_measured")
        row["first_verdict_ge2_experts_14152"] = row.get(
            "first_verdict_ge2_experts")
        row["pre_first_formal_ge2_calls_14152"] = bool(len(pre_calls) >= 2)
        # PIM timing from base enrich_b
        row["pim_pre_verdict_calls_14152"] = int(
            row.get("pim_pre_verdict_calls") or 0)
        row["pim_post_last_check_calls_14152"] = int(
            row.get("pim_post_last_check_calls") or 0)
        row["pim_proactive_sample_14152"] = bool(
            int(row.get("pim_pre_verdict_calls") or 0) > 0)
        row["pim_post_lc_sample_14152"] = bool(
            int(row.get("pim_post_last_check_calls") or 0) > 0)
    else:
        for k in ("last_check_returns_14152", "last_check_rewrite_only_14152",
                  "active_retests_14152", "post_lc_retests_14152",
                  "first_finish_returned_14152",
                  "first_finish_measured_tools_count_14152",
                  "pre_first_formal_calls_count_14152",
                  "pre_first_formal_call_tools_14152",
                  "first_verdict_both_measured_14152",
                  "first_verdict_ge2_experts_14152",
                  "pre_first_formal_ge2_calls_14152",
                  "pim_pre_verdict_calls_14152",
                  "pim_post_last_check_calls_14152",
                  "pim_proactive_sample_14152", "pim_post_lc_sample_14152"):
            row[k] = None
    # Abstention reason fields
    row["abstention_reason_overall_14152"] = rec.get("abstention_reason_overall")
    row["abstention_reason_local_14152"] = rec.get("abstention_reason_local")
    row["abstention_kind_overall_14152"] = rec.get("abstention_kind_overall")
    row["abstention_kind_local_14152"] = rec.get("abstention_kind_local")
    row["abstention_fields_available_14152"] = (
        "abstention_reason_overall" in rec or "abstention_kind_overall" in rec)
    # Validation / budget details
    vv = rec.get("verdict_validation") or {}
    checks = vv.get("checks") or []
    failed_checks = [c for c in checks if isinstance(c, dict)
                     and c.get("status") == "failed"]
    reasons = [str(c.get("reason")) for c in failed_checks]
    row["verdict_validation_failed_flag_14152"] = bool(
        rec.get("verdict_validation_failed") or
        rec.get("verdict_status") == "verdict_validation_failed" or
        vv.get("status") == "failed")
    row["verdict_validation_failed_reasons_14152"] = reasons
    row["verdict_validation_failed_budget_reason_14152"] = bool(
        row["verdict_validation_failed_flag_14152"] and
        any("budget" in r.lower() for r in reasons))
    row["session_budget_exhausted_14152"] = bool(
        rec.get("halting_reason") == "budget_exhausted" or
        (rec.get("counters") or {}).get("budget_exhausted") or
        (rec.get("phase_protocol") or {}).get("turn_counts", {}).get(
            "budget_exhausted") or
        row.get("halting_reason") == "budget_exhausted")
    row["forced_conclusion_count_14152"] = int(
        rec.get("forced_conclusion_count") or
        (rec.get("phase_protocol") or {}).get("forced_conclusion_count") or 0)
    row["final_label_conflict_14152"] = bool(
        local == "Tampered" and verdict != "Fake")
    # duplicate call requests
    if phased:
        row["duplicate_skipped_call_requests_14152"] = sum(
            1 for tr in trs if tr.get("call_outcome") == "duplicate_skipped")
    else:
        tmeta = (trace or {}).get("metadata") or {}
        val = rec.get("suppressed_duplicate_count")
        if val is None:
            val = (rec.get("counters") or {}).get("suppressed_duplicate_count")
        if val is None:
            val = tmeta.get("skipped_duplicate_calls")
        row["duplicate_skipped_call_requests_14152"] = val
    # Raw cost fields directly from rec (consistent across arms)
    row["record_investigation_elapsed_s_14152"] = rec.get(
        "investigation_elapsed_s")
    row["record_formal_verdict_elapsed_s_14152"] = rec.get(
        "formal_verdict_elapsed_s")
    row["record_review_elapsed_s_14152"] = rec.get("review_elapsed_s")
    row["record_synthesis_elapsed_s_14152"] = rec.get("synthesis_elapsed_s")
    row["record_end_to_end_elapsed_s_14152"] = rec.get(
        "end_to_end_elapsed_s")
    row["record_total_elapsed_s_14152"] = rec.get("total_elapsed_s")
    row["record_input_tokens_14152"] = rec.get("input_tokens")
    row["record_generated_tokens_14152"] = rec.get("generated_tokens")
    row["record_peak_vram_gb_14152"] = rec.get("peak_vram_gb")
    row["record_format_retries_14152"] = rec.get("format_retries")
    row["record_truncated_calls_14152"] = rec.get("truncated_calls")
    row["record_protocol_violations_14152"] = rec.get("protocol_violations")
    row["record_synthesis_status_14152"] = rec.get("synthesis_status")
    row["record_frozen_fields_preserved_14152"] = rec.get(
        "synthesis_frozen_fields_preserved")
    row["record_evidence_chain_preserved_14152"] = rec.get(
        "synthesis_evidence_chain_preserved")
    row["record_pim_called_14152"] = bool(
        rec.get("pim_called") or "pim" in order)
    # PIM evidence token count for raw call count when available
    chain = (trace or {}).get("evidence_chain") or []
    row["pim_evidence_count_14152"] = sum(
        1 for tok in chain if (tok.get("call_id") == "pim" or
                               tok.get("source") == "pim_expert"))
    # Adoption analysis
    row = augment_adoption_14152(rec, row, arm, sample, trace, trs)
    return row


def augment_adoption_14152(rec, row, arm, sample, trace, trs):
    meta = (trace or {}).get("metadata") or {}
    adopt = meta.get("candidate_adoption_audit") or {}
    cands = [c for c in (adopt.get("candidates") or []) if isinstance(c, dict)]
    final_raw = _final_raw_output(trace, trs, rec)
    clean_text = a151._clean_output_text(final_raw, rec)
    final_regions = a151._final_regions_from_record(rec)
    final_local = str(row.get("local_manipulation") or rec.get(
        "local_manipulation") or "")
    for c in cands:
        cited = a151._candidate_cited_by_final_bbox(c, final_regions)
        excluded = _excluded_by_structure_14152(c, clean_text)
        c["cited_by_final_bbox_15151"] = cited
        c["excluded_by_visible_structure_15151"] = excluded
        c["adopted_refined_15151"] = bool(
            final_local == "Tampered" and cited and not excluded)
    strong_tf = [
        c for c in cands
        if ((c.get("per_source_strength") or {}).get("trufor") or {}).get(
            "strong_candidate")]
    strong_tf_adopted = [c for c in strong_tf if c.get("adopted_refined_15151")]
    strong_tf_not_adopted = [
        c for c in strong_tf if not c.get("adopted_refined_15151")]
    for c in strong_tf_not_adopted:
        c["rejection_class"] = _classify_rejection_14152(c, clean_text)
    dual = [
        c for c in cands
        if c.get("two_local_experts_same_region_support")
        and c.get("trufor_region_response") is not None
        and c.get("pim_region_response") is not None]
    for c in dual:
        c["adopted_dual_refined_14152"] = bool(c.get("adopted_refined_15151"))
    pim_events = a151._pim_candidate_events(
        rec, trace, row, sample, cands, clean_text)
    pim_nonconfirm = a151._pim_nonconfirmation_details(
        rec, trace, row, strong_tf_not_adopted, clean_text)
    # "downgrade" means final local is no longer Tampered; a non-cited strong
    # candidate on a sample that still concludes Tampered is not a downgrade.
    pim_nonconfirm = [
        x for x in pim_nonconfirm
        if str(x.get("final_local")) in ("Uncertain", "Not tampered")]
    misref = a151._misreference_checks(rec, trace, row, clean_text, cands)
    synth = rec.get("synthesis") or row.get("synthesis") or ""
    low_probe = a151._low_probe_checks(
        rec, trace, row, clean_text, synth)
    # Broaden the low-PROBE/local-Tampered conflict audit: a low PROBE score
    # must not be treated as blocking overall Fake once local Tampered is
    # supported (including label-conflict/validation failures without the
    # literal word "矛盾").
    probe = low_probe.get("probe_score")
    probe_low = isinstance(probe, (int, float)) and probe < 0.2
    blocks_re = re.compile(
        r"(?:probe[^。；;\n]{0,40}(?:低分|低|低档|低位)[^。；;\n]{0,40}"
        r"(?:不支持|无法|不能|不兼容|阻止|抵消|否定)[^。；;\n]{0,30}"
        r"(?:整体|fake|局部|tampered|假)|"
        r"(?:无法|不能|不应)[^。；;\n]{0,20}(?:将)?整体[^。；;\n]{0,20}"
        r"(?:改为|设为|判为)[^。；;\n]{0,10}(?:fake|假))", re.I)
    blocks_sents = [cl for cl in _clauses(clean_text)
                    if re.search(r"probe", cl, re.I) and blocks_re.search(cl)]
    final_local_now = str(row.get("local_manipulation") or "")
    final_label_conflict = bool(
        probe_low and final_local_now == "Tampered"
        and row.get("verdict") != "Fake")
    val_conflict = bool(
        probe_low and final_local_now == "Tampered"
        and row.get("final_label_conflict_14152"))
    strict_conflict = bool(
        probe_low and (low_probe.get("conflict_wording_sentences") or []))
    low_probe["low_probe_blocks_overall_fake_wording"] = bool(
        probe_low and blocks_sents)
    low_probe["low_probe_blocks_overall_fake_sentences"] = blocks_sents[:5]
    low_probe["low_probe_local_tampered_label_conflict"] = final_label_conflict
    low_probe["low_probe_strict_conflict_wording"] = strict_conflict
    low_probe["low_probe_conflict_wording"] = bool(
        strict_conflict or final_label_conflict or val_conflict)
    low_probe["low_probe_local_tampered_with_conflict_wording"] = bool(
        probe_low and final_local_now == "Tampered" and
        (strict_conflict or final_label_conflict or val_conflict))
    low_probe["low_probe_local_tampered_conflict_error"] = bool(
        low_probe["low_probe_local_tampered_with_conflict_wording"])
    has_adoption_audit = bool(adopt and (meta.get("candidate_adoption_audit")
                                         is not None))
    pim_called = bool(row.get("record_pim_called_14152")
                      or row.get("pim_called"))
    chain = (trace or {}).get("evidence_chain") or []
    pim_prc_available = any(
        isinstance(t.get("pim_region_check"), dict)
        for t in chain if (t.get("call_id") == "pim" or
                           t.get("source") == "pim_expert")) or bool(
        rec.get("pim_region_check"))
    # Structure-related local FP (unedited sample predicted Tampered).
    structure_fp = None
    if (not row.get("edited")) and final_local == "Tampered":
        seg_texts = []
        for c in cands:
            seg_texts.extend(s for s in (c.get("discussion_segments_raw") or [])
                             if isinstance(s, str))
        stext = clean_text + " " + " ".join(seg_texts)
        terms = sorted({m.group(0) for m in STRUCTURE_TERM_RE.finditer(stext)})
        pos_claims = _structure_positive_claim(stext)
        structure_fp = {
            "sample_id": row["sample_id"],
            "structure_terms": terms,
            "structure_mentioned": bool(terms),
            "positive_structure_claims": pos_claims[:5],
            "structure_positive_claim": bool(pos_claims),
            "final_code_grade": row.get("verdict"),
            "final_local": final_local,
            "excerpt": stext[:800],
        }
    rej_counts = Counter(c.get("rejection_class") for c in strong_tf_not_adopted)
    adoption = {
        "available": has_adoption_audit,
        "candidate_count": len(cands),
        "strong_trufor_candidates": strong_tf,
        "strong_trufor_adopted": strong_tf_adopted,
        "strong_trufor_not_adopted": strong_tf_not_adopted,
        "rejection_class_counts": dict(rej_counts),
        "dual_same_region_candidates": dual,
        "pim_candidate_events": pim_events,
        "pim_nonconfirmation_details": pim_nonconfirm,
        "misreference": misref,
        "low_probe": low_probe,
        "structure_related_local_fp": structure_fp,
        "pim_prc_available": pim_prc_available,
        "pim_called": pim_called,
        "final_clean_text": clean_text,
        "final_raw_text": final_raw,
        "candidate_records": cands,
    }
    row["adoption_14152"] = adoption
    row.update({
        "adoption_audit_available_14152": has_adoption_audit,
        "pim_prc_available_14152": pim_prc_available,
        "pim_called_14152": pim_called,
        "has_strong_trufor_candidate_14152": bool(strong_tf),
        "strong_trufor_adopted_candidates_14152": len(strong_tf_adopted),
        "strong_trufor_not_adopted_candidates_14152": len(strong_tf_not_adopted),
        "strong_trufor_adopted_samples_14152": bool(strong_tf_adopted),
        "strong_trufor_rejection_class_counts_14152": dict(rej_counts),
        "dual_same_region_count_14152": len(dual),
        "dual_same_region_adopted_count_14152": sum(
            bool(c.get("adopted_dual_refined_14152")) for c in dual),
        "pim_new_candidate_events_14152": len(pim_events),
        "pim_new_candidate_adopted_14152": sum(
            bool(e.get("adopted_as_tampered")) for e in pim_events),
        "pim_localization_improved_14152": sum(
            bool(e.get("localization_improved_vs_trufor")) for e in pim_events),
        "pim_localization_improved_not_adopted_14152": sum(
            bool(e.get("localization_improved_vs_trufor"))
            and not bool(e.get("adopted_as_tampered")) for e in pim_events),
        "pim_nonconfirmation_downgrade_suspect_14152": bool(pim_nonconfirm),
        "misreference_suspect_count_14152": misref.get("suspect_count", 0),
        "low_probe_conflict_wording_14152": bool(low_probe.get(
            "low_probe_conflict_wording")),
        "low_probe_local_tampered_conflict_14152": bool(low_probe.get(
            "low_probe_local_tampered_conflict_error", low_probe.get(
                "low_probe_local_tampered_with_conflict_wording"))),
        "structure_related_local_fp_14152": bool(
            structure_fp and structure_fp.get("structure_positive_claim")),
    })
    return row


# ---------------------------------------------------------------------------
# Detection / localization metrics
# ---------------------------------------------------------------------------

def _outcome_for_label(pred, truth, possible):
    if pred == "Uncertain":
        return "abstain"
    return "correct" if pred == truth else "wrong"


def detection_metrics(rows: List[dict]) -> dict:
    n = len(rows)
    real = [r for r in rows if r["label"] == "Real"]
    fake = [r for r in rows if r["label"] == "Fake"]
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"]]
    overall_correct = sum(bool(r["overall_correct"]) for r in rows)
    overall_abstain = sum(r["verdict"] == "Uncertain" for r in rows)
    local_correct = sum(bool(r["local_correct"]) for r in rows)
    local_abstain = sum(r["local_manipulation"] == "Uncertain" for r in rows)
    both_correct = sum(bool(r["both_correct"]) for r in rows)

    # overall binary (Fake positive, Real negative); abstain counts as not positive
    tp = sum(r["label"] == "Fake" and r["verdict"] == "Fake" for r in rows)
    fp = sum(r["label"] == "Real" and r["verdict"] == "Fake" for r in rows)
    fn = sum(r["label"] == "Fake" and r["verdict"] != "Fake" for r in rows)
    tn = sum(r["label"] == "Real" and r["verdict"] == "Real" for r in rows)
    fake_missed = sum(r["label"] == "Fake" and r["verdict"] == "Real" for r in rows)
    fake_abstain = sum(r["label"] == "Fake" and r["verdict"] == "Uncertain"
                       for r in rows)
    real_correct = sum(r["label"] == "Real" and r["verdict"] == "Real"
                       for r in rows)
    real_fp = sum(r["label"] == "Real" and r["verdict"] == "Fake" for r in rows)
    real_abstain = sum(r["label"] == "Real" and r["verdict"] == "Uncertain"
                       for r in rows)
    p_overall = rate(tp, tp + fp)
    r_overall = rate(tp, tp + fn)
    f1_overall = (round(2 * p_overall * r_overall / (p_overall + r_overall), 4)
                  if p_overall is not None and r_overall is not None
                  and (p_overall + r_overall) > 0 else None)
    tpr_overall = rate(tp, len(fake))
    tnr_overall = rate(tn, len(real))
    ba_overall = (round(((tpr_overall or 0) + (tnr_overall or 0)) / 2, 4)
                  if fake and real else None)

    # local binary (Tampered positive among edited; Not tampered negative)
    ltp = sum(r["edited"] and r["local_manipulation"] == "Tampered"
              for r in rows)
    lfp = sum((not r["edited"]) and r["local_manipulation"] == "Tampered"
              for r in rows)
    lfn = sum(r["edited"] and r["local_manipulation"] != "Tampered"
              for r in rows)
    ltn = sum((not r["edited"]) and
              r["local_manipulation"] == "Not tampered" for r in rows)
    edited_missed = sum(r["edited"] and
                        r["local_manipulation"] == "Not tampered" for r in rows)
    edited_abstain = sum(r["edited"] and
                         r["local_manipulation"] == "Uncertain" for r in rows)
    unedited_correct = sum((not r["edited"]) and
                           r["local_manipulation"] == "Not tampered" for r in rows)
    unedited_fp = sum((not r["edited"]) and
                      r["local_manipulation"] == "Tampered" for r in rows)
    unedited_abstain = sum((not r["edited"]) and
                           r["local_manipulation"] == "Uncertain" for r in rows)
    p_local = rate(ltp, ltp + lfp)
    r_local = rate(ltp, ltp + lfn)
    f1_local = (round(2 * p_local * r_local / (p_local + r_local), 4)
                if p_local is not None and r_local is not None
                and (p_local + r_local) > 0 else None)
    ltpr = rate(ltp, len(edited))
    ltnr = rate(ltn, len(unedited))
    ba_local = (round(((ltpr or 0) + (ltnr or 0)) / 2, 4)
                if edited and unedited else None)

    bbox_vals = [float(r.get("iou_bbox") or 0.0) for r in edited]
    pixel_vals = [float(r.get("iou_pixel") or 0.0) for r in edited]
    detected_edited = [r for r in edited
                       if r.get("local_manipulation") == "Tampered"]
    bbox_hit01 = sum(v >= 0.1 for v in bbox_vals)
    pixel_hit01 = sum(v >= 0.1 for v in pixel_vals)
    loc_hit01 = sum((r.get("local_manipulation") == "Tampered" and
                     float(r.get("iou_pixel") or 0.0) >= 0.1) for r in edited)
    loc_hit_bbox01 = sum(
        (r.get("local_manipulation") == "Tampered" and
         float(r.get("iou_bbox") or 0.0) >= 0.1) for r in edited)
    return {
        "n": n, "edited_n": len(edited), "unedited_n": len(unedited),
        "real_n": len(real), "fake_n": len(fake),
        "overall_correct": overall_correct,
        "overall_accuracy": rate(overall_correct, n),
        "overall_abstain": overall_abstain,
        "overall_abstain_rate": rate(overall_abstain, n),
        "overall_wrong": n - overall_correct - overall_abstain,
        "overall_tp_fake": tp, "overall_fp_fake": fp,
        "overall_fn_fake": fn, "overall_tn_real": tn,
        "overall_precision": p_overall,
        "overall_recall": r_overall,
        "overall_f1": f1_overall,
        "overall_balanced_accuracy": ba_overall,
        "real_correct": real_correct,
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "fake_detected": tp,
        "fake_missed": fake_missed,
        "fake_abstain": fake_abstain,
        "local_correct": local_correct,
        "local_accuracy": rate(local_correct, n),
        "local_abstain": local_abstain,
        "local_wrong": n - local_correct - local_abstain,
        "local_tp_tampered": ltp,
        "local_fp_tampered": lfp,
        "local_fn_tampered": lfn,
        "local_tn_not_tampered": ltn,
        "local_precision": p_local,
        "local_recall": r_local,
        "local_f1": f1_local,
        "local_balanced_accuracy": ba_local,
        "edited_tampered_detected": ltp,
        "local_tampered_detected_edited": ltp,
        "edited_missed": edited_missed,
        "edited_abstain": edited_abstain,
        "unedited_not_tampered_correct": unedited_correct,
        "unedited_local_fp": unedited_fp,
        "local_fp_unedited": unedited_fp,
        "unedited_abstain": unedited_abstain,
        "both_correct": both_correct,
        "both_correct_rate": rate(both_correct, n),
        "iou_bbox_mean_edited": mean(bbox_vals),
        "iou_pixel_mean_edited": mean(pixel_vals),
        "iou_bbox_mean_detected_tampered": mean(
            [r.get("iou_bbox") for r in detected_edited]),
        "iou_pixel_mean_detected_tampered": mean(
            [r.get("iou_pixel") for r in detected_edited]),
        "iou_bbox_mean_detected_subset": mean(
            [r.get("iou_bbox") for r in detected_edited]),
        "iou_pixel_mean_detected_subset": mean(
            [r.get("iou_pixel") for r in detected_edited]),
        "localization_hit_bbox_ge_0.1_n": bbox_hit01,
        "localization_hit_bbox_ge_0.1_rate": rate(bbox_hit01, len(edited)),
        "localization_hit_pixel_ge_0.1_n": pixel_hit01,
        "localization_hit_pixel_ge_0.1_rate": rate(pixel_hit01, len(edited)),
        "local_tampered_and_localization_hit_pixel_ge_0.1_n": loc_hit01,
        "local_tampered_and_localization_hit_bbox_ge_0.1_n": loc_hit_bbox01,
        "verdict_validation_failed_n": sum(
            bool(r.get("verdict_validation_failed_flag_14152")) for r in rows),
        "final_label_conflict_n": sum(
            bool(r.get("final_label_conflict_14152")) for r in rows),
        "synthesis_completed_n": sum(
            r.get("record_synthesis_status_14152") == "completed" for r in rows),
    }


def basic_behavior_metrics(rows: List[dict]) -> dict:
    n = len(rows)
    ft = Counter(r.get("first_tool") for r in rows)
    ec = Counter(len(r.get("executed_order") or []) for r in rows)
    return {
        "n": n,
        "first_tool_distribution": {
            k: ft.get(k, 0) for k in ("probe", "trufor", "pim", None)},
        "first_tool_rates": {
            k: rate(ft.get(k, 0), n) for k in ("probe", "trufor", "pim")},
        "single_expert_n": ec.get(1, 0),
        "double_expert_n": ec.get(2, 0),
        "triple_expert_n": ec.get(3, 0),
        "expert_count_distribution": {str(k): v for k, v in sorted(
            ec.items(), key=lambda x: (x[0] is None, x[0]))},
        "pim_called_n": sum(bool(r.get("pim_called_14152")) for r in rows),
        "pim_call_rate": rate(sum(bool(r.get("pim_called_14152")) for r in rows), n),
        "expert_calls_mean": mean([r.get("expert_calls") for r in rows]),
        "model_turns_mean": mean([r.get("model_turns") for r in rows]),
    }


def order_effect_metrics(rows: List[dict]) -> dict:
    by_order = defaultdict(list)
    for r in rows:
        order = tuple(r.get("executed_order") or [])
        by_order[order].append(r)
    out = []
    for order, rs in sorted(by_order.items(),
                            key=lambda kv: (-len(kv[1]), kv[0])):
        dm = detection_metrics(rs)
        out.append({
            "order": " > ".join(order) if order else "none",
            "n": len(rs),
            "sample_ids": [r["sample_id"] for r in rs],
            "first_tool": order[0] if order else None,
            "overall_correct": dm["overall_correct"],
            "overall_accuracy": dm["overall_accuracy"],
            "overall_abstain": dm["overall_abstain"],
            "local_correct": dm["local_correct"],
            "local_accuracy": dm["local_accuracy"],
            "both_correct": dm["both_correct"],
            "edited_tampered_detected": dm["edited_tampered_detected"],
            "unedited_local_fp": dm["unedited_local_fp"],
            "edited_abstain": dm["edited_abstain"],
            "unedited_abstain": dm["unedited_abstain"],
            "iou_bbox_mean_edited": dm["iou_bbox_mean_edited"],
            "iou_pixel_mean_edited": dm["iou_pixel_mean_edited"],
            "pim_called_n": sum(bool(r.get("pim_called_14152")) for r in rs),
        })
    return {"n_orders": len(out), "orders": out}


def autonomy_metrics_14152(rows: List[dict], arm: str) -> dict:
    n = len(rows)
    phased = arm in ("B", "C")
    dm = detection_metrics(rows)
    ft = Counter(r.get("first_tool") for r in rows)
    order_groups = order_effect_metrics(rows)
    ec = Counter(len(r.get("executed_order") or []) for r in rows)
    clear_rows = [r for r in rows
                  if r.get("first_call_rating_14152") == "clear_local_suspicion"]
    spec_rows = [r for r in rows if r.get("first_specific_local_suspicion_14152")]
    out = {
        "n": n,
        "first_tool_distribution": {k: ft.get(k, 0) for k in
                                    ("probe", "trufor", "pim", None)},
        "first_tool_rates": {k: rate(ft.get(k, 0), n)
                             for k in ("probe", "trufor", "pim")},
        "clear_local_suspicion_rated_n": len(clear_rows),
        "clear_local_suspicion_local_first_n": sum(
            r.get("first_tool") in ("trufor", "pim") for r in clear_rows),
        "clear_local_suspicion_local_first_rate": rate(
            sum(r.get("first_tool") in ("trufor", "pim") for r in clear_rows),
            len(clear_rows)) if clear_rows else None,
        "first_specific_local_suspicion_n": len(spec_rows),
        "first_specific_local_suspicion_local_first_n": sum(
            r.get("first_tool") in ("trufor", "pim") for r in spec_rows),
        "first_specific_local_suspicion_local_first_rate": rate(
            sum(r.get("first_tool") in ("trufor", "pim") for r in spec_rows),
            len(spec_rows)) if spec_rows else None,
        "single_expert_n": ec.get(1, 0),
        "double_expert_n": ec.get(2, 0),
        "triple_expert_n": ec.get(3, 0),
        "single_expert_rate": rate(ec.get(1, 0), n),
        "double_expert_rate": rate(ec.get(2, 0), n),
        "triple_expert_rate": rate(ec.get(3, 0), n),
        "expert_count_distribution": {str(k): v for k, v in sorted(
            ec.items(), key=lambda x: (x[0] is None, x[0]))},
        "order_effect": order_groups,
        "pim_first_call_n": sum(bool(r.get("pim_first_call_14152")) for r in rows),
        "pim_first_call_rate": rate(sum(
            bool(r.get("pim_first_call_14152")) for r in rows), n),
        "pim_called_n": sum(bool(r.get("pim_called_14152")) for r in rows),
        "pim_call_rate": rate(sum(
            bool(r.get("pim_called_14152")) for r in rows), n),
        "no_probe_overall_abstain_n": sum(
            bool(r.get("no_probe_overall_abstain_14152")) for r in rows),
        "no_probe_overall_abstain_samples": [
            r["sample_id"] for r in rows
            if r.get("no_probe_overall_abstain_14152")],
        "no_local_expert_local_abstain_n": sum(
            bool(r.get("no_local_expert_local_abstain_14152")) for r in rows),
        "no_local_expert_local_abstain_samples": [
            r["sample_id"] for r in rows
            if r.get("no_local_expert_local_abstain_14152")],
    }
    if phased:
        g_measured = sum(
            str(r.get("first_verdict_global_status")) == "Measured"
            for r in rows)
        l_measured = sum(
            str(r.get("first_verdict_local_status")) == "Measured"
            for r in rows)
        both_measured = sum(
            bool(r.get("first_verdict_both_measured_14152")) for r in rows)
        pair_counts = Counter(
            (str(r.get("first_verdict_global_status")) == "Measured",
             str(r.get("first_verdict_local_status")) == "Measured")
            for r in rows)
        out.update({
            "first_verdict_global_measured_n": g_measured,
            "first_verdict_local_measured_n": l_measured,
            "first_verdict_both_measured_n": both_measured,
            "first_verdict_only_overall_measured_n": pair_counts.get((True, False), 0),
            "first_verdict_only_local_measured_n": pair_counts.get((False, True), 0),
            "first_verdict_neither_measured_n": pair_counts.get((False, False), 0),
            "first_verdict_global_status_distribution": dict(Counter(
                str(r.get("first_verdict_global_status")) for r in rows)),
            "first_verdict_local_status_distribution": dict(Counter(
                str(r.get("first_verdict_local_status")) for r in rows)),
            "first_verdict_definite_overall_without_global_n": sum(
                bool(r.get("first_verdict_definite_overall_without_global"))
                for r in rows),
            "first_verdict_definite_overall_without_global_samples": [
                r["sample_id"] for r in rows
                if r.get("first_verdict_definite_overall_without_global")],
            "first_verdict_definite_local_without_local_n": sum(
                bool(r.get("first_verdict_definite_local_without_local"))
                for r in rows),
            "first_verdict_definite_local_without_local_samples": [
                r["sample_id"] for r in rows
                if r.get("first_verdict_definite_local_without_local")],
            "first_verdict_unmeasured_definite_classes": dict(Counter(
                r.get("first_verdict_unmeasured_definite_class") for r in rows
                if r.get("first_verdict_unmeasured_definite_class"))),
            "first_verdict_ge2_experts_n": sum(
                bool(r.get("first_verdict_ge2_experts_14152")) for r in rows),
            "first_verdict_ge2_experts_rate": rate(
                sum(bool(r.get("first_verdict_ge2_experts_14152"))
                    for r in rows), n),
            "pre_first_formal_calls_total": sum(
                int(r.get("pre_first_formal_calls_count_14152") or 0)
                for r in rows),
            "pre_first_formal_calls_distribution": {
                str(k): v for k, v in sorted(Counter(
                    int(r.get("pre_first_formal_calls_count_14152") or 0)
                    for r in rows).items())},
            "pre_first_formal_ge2_calls_n": sum(
                bool(r.get("pre_first_formal_ge2_calls_14152")) for r in rows),
            "pre_first_formal_ge2_calls_rate": rate(
                sum(bool(r.get("pre_first_formal_ge2_calls_14152"))
                    for r in rows), n),
            "active_retests_total": sum(
                int(r.get("active_retests_14152") or 0) for r in rows),
            "active_retest_samples_n": sum(
                int(r.get("active_retests_14152") or 0) > 0 for r in rows),
            "active_retest_sample_rate": rate(
                sum(int(r.get("active_retests_14152") or 0) > 0
                    for r in rows), n),
            "post_last_check_retests_total": sum(
                int(r.get("post_lc_retests_14152") or 0) for r in rows),
            "post_last_check_retest_samples_n": sum(
                int(r.get("post_lc_retests_14152") or 0) > 0 for r in rows),
            "post_last_check_retest_sample_rate": rate(
                sum(int(r.get("post_lc_retests_14152") or 0) > 0
                    for r in rows), n),
            "last_check_returns_total": sum(
                int(r.get("last_check_returns_14152") or 0) for r in rows),
            "last_check_returns_samples_n": sum(
                int(r.get("last_check_returns_14152") or 0) > 0
                for r in rows),
            "last_check_rewrite_only_total": sum(
                int(r.get("last_check_rewrite_only_14152") or 0)
                for r in rows),
            "first_finish_returned_samples_n": sum(
                bool(r.get("first_finish_returned_14152")) for r in rows),
            "first_finish_returned_samples": [
                r["sample_id"] for r in rows
                if r.get("first_finish_returned_14152")],
            "first_finish_returned_rate": rate(
                sum(bool(r.get("first_finish_returned_14152"))
                    for r in rows), n),
            "first_finish_measured_tool_count_distribution": dict(Counter(
                str(r.get("first_finish_measured_tools_count_14152"))
                for r in rows)),
            "pim_pre_verdict_calls_total": sum(
                int(r.get("pim_pre_verdict_calls_14152") or 0)
                for r in rows),
            "pim_post_last_check_calls_total": sum(
                int(r.get("pim_post_last_check_calls_14152") or 0)
                for r in rows),
            "pim_proactive_samples_n": sum(
                bool(r.get("pim_proactive_sample_14152")) for r in rows),
            "pim_proactive_review_non_first_samples_n": sum(
                r.get("first_tool") != "pim" and
                int(r.get("pim_pre_verdict_calls_14152") or 0) > 0
                for r in rows),
            "pim_proactive_review_non_first_calls_total": sum(
                int(r.get("pim_pre_verdict_calls_14152") or 0)
                for r in rows if r.get("first_tool") != "pim"),
            "pim_proactive_review_non_first_samples": [
                r["sample_id"] for r in rows if r.get("first_tool") != "pim"
                and int(r.get("pim_pre_verdict_calls_14152") or 0) > 0],
            "pim_post_lc_samples_n": sum(
                bool(r.get("pim_post_lc_sample_14152")) for r in rows),
        })
    else:
        for k in ("first_verdict_both_measured_n", "first_verdict_ge2_experts_n",
                  "first_verdict_ge2_experts_rate",
                  "pre_first_formal_calls_total", "pre_first_formal_ge2_calls_n",
                  "pre_first_formal_ge2_calls_rate", "active_retests_total",
                  "active_retest_samples_n", "active_retest_sample_rate",
                  "post_last_check_retests_total",
                  "post_last_check_retest_samples_n",
                  "post_last_check_retest_sample_rate",
                  "last_check_returns_total", "last_check_returns_samples_n",
                  "last_check_rewrite_only_total",
                  "first_finish_returned_samples_n",
                  "first_finish_returned_samples",
                  "first_finish_returned_rate",
                  "first_finish_measured_tool_count_distribution",
                  "pim_pre_verdict_calls_total",
                  "pim_post_last_check_calls_total",
                  "pim_proactive_samples_n", "pim_post_lc_samples_n",
                  "pim_proactive_review_non_first_samples_n",
                  "pim_proactive_review_non_first_calls_total",
                  "pim_proactive_review_non_first_samples"):
            out[k] = None
    # PIM raw call count if available via record pim_fields? fallback pim_called
    out["no_probe_overall_abstain_rate"] = rate(
        out["no_probe_overall_abstain_n"], n)
    out["no_local_expert_local_abstain_rate"] = rate(
        out["no_local_expert_local_abstain_n"], n)
    out["detection_abstain_overall"] = dm["overall_abstain"]
    out["detection_abstain_local"] = dm["local_abstain"]
    return out


def stability_cost_metrics(rows: List[dict], arm: str) -> dict:
    n = len(rows)
    def stat(key):
        vals = [r.get(key) for r in rows]
        return {"sum": round(sum(float(v or 0) for v in vals), 2),
                "mean": mean(vals), "median": median(vals), "p95": p95(vals)}
    def avail(key):
        return sum(1 for r in rows if r.get(key) is not None)
    session_budget = [r for r in rows
                      if bool(r.get("session_budget_exhausted_14152"))]
    validation_failed = [r for r in rows
                         if bool(r.get("verdict_validation_failed_flag_14152"))]
    validation_budget = [r for r in validation_failed
                         if bool(r.get("verdict_validation_failed_budget_reason_14152"))]
    validation_other = [r for r in validation_failed
                        if not bool(r.get("verdict_validation_failed_budget_reason_14152"))]
    forced = [r for r in rows
              if int(r.get("forced_conclusion_count_14152") or 0) > 0]
    conflicts = [r for r in rows if r.get("final_label_conflict_14152")]
    duplicates = [r for r in rows
                  if (r.get("duplicate_skipped_call_requests_14152") or 0) > 0]
    out = {
        "n": n,
        "expert_calls_total": sum(int(r.get("expert_calls") or 0) for r in rows),
        "expert_calls_mean": mean([r.get("expert_calls") for r in rows]),
        "expert_calls_median": median([r.get("expert_calls") for r in rows]),
        "expert_calls_p95": p95([r.get("expert_calls") for r in rows]),
        "expert_calls_distribution": {str(k): v for k, v in sorted(Counter(
            int(r.get("expert_calls") or 0) for r in rows).items())},
        "model_turns_total": sum(int(r.get("model_turns") or 0) for r in rows),
        "model_turns_mean": mean([r.get("model_turns") for r in rows]),
        "model_turns_median": median([r.get("model_turns") for r in rows]),
        "model_turns_p95": p95([r.get("model_turns") for r in rows]),
        "format_retries_total": sum(
            int(r.get("record_format_retries_14152") or 0) for r in rows),
        "format_retries_samples_n": sum(
            int(r.get("record_format_retries_14152") or 0) > 0 for r in rows),
        "truncated_calls_total": sum(
            int(r.get("record_truncated_calls_14152") or 0) for r in rows),
        "truncated_calls_samples_n": sum(
            int(r.get("record_truncated_calls_14152") or 0) > 0 for r in rows),
        "protocol_violations_total": sum(
            int(r.get("record_protocol_violations_14152") or 0) for r in rows),
        "duplicate_skipped_call_requests_total": sum(
            int(r.get("duplicate_skipped_call_requests_14152") or 0)
            if r.get("duplicate_skipped_call_requests_14152") is not None
            else 0 for r in rows),
        "duplicate_skipped_samples_n": len(duplicates),
        "duplicate_skipped_samples": [r["sample_id"] for r in duplicates],
        "duplicate_field_available_n": sum(
            1 for r in rows
            if r.get("duplicate_skipped_call_requests_14152") is not None),
        "input_tokens_total": sum(
            int(r.get("record_input_tokens_14152") or 0) for r in rows),
        "input_tokens_mean": mean([r.get("record_input_tokens_14152") for r in rows]),
        "generated_tokens_total": sum(
            int(r.get("record_generated_tokens_14152") or 0) for r in rows),
        "generated_tokens_mean": mean(
            [r.get("record_generated_tokens_14152") for r in rows]),
        "peak_vram_gb_max": max(
            (float(r.get("record_peak_vram_gb_14152") or 0) for r in rows),
            default=None),
        "peak_vram_gb_mean": mean(
            [r.get("record_peak_vram_gb_14152") for r in rows]),
        "session_budget_exhausted_n": len(session_budget),
        "session_budget_exhausted_samples": [r["sample_id"] for r in session_budget],
        "forced_conclusion_n": len(forced),
        "forced_conclusion_samples": [r["sample_id"] for r in forced],
        "verdict_validation_failed_n": len(validation_failed),
        "verdict_validation_failed_samples": [
            r["sample_id"] for r in validation_failed],
        "verdict_validation_failed_budget_reason_n": len(validation_budget),
        "verdict_validation_failed_budget_reason_samples": [
            r["sample_id"] for r in validation_budget],
        "verdict_validation_failed_other_n": len(validation_other),
        "verdict_validation_failed_other_samples": [
            r["sample_id"] for r in validation_other],
        "final_label_conflict_n": len(conflicts),
        "final_label_conflicts_samples": [r["sample_id"] for r in conflicts],
        "synthesis_completed_n": sum(
            r.get("record_synthesis_status_14152") == "completed" for r in rows),
        "synthesis_completion_rate": rate(sum(
            r.get("record_synthesis_status_14152") == "completed"
            for r in rows), n),
        "synthesis_status_distribution": dict(Counter(
            r.get("record_synthesis_status_14152") for r in rows)),
        "frozen_fields_preserved_n": sum(
            bool(r.get("record_frozen_fields_preserved_14152")) for r in rows),
        "evidence_chain_preserved_n": sum(
            bool(r.get("record_evidence_chain_preserved_14152")) for r in rows),
        "formal_verdict_elapsed_available_n": avail(
            "record_formal_verdict_elapsed_s_14152"),
        "review_elapsed_available_n": avail("record_review_elapsed_s_14152"),
        "timing_note": ("records store investigation_elapsed_s as the whole "
                        "pre-synthesis session (investigation + formal verdict + "
                        "review phases combined), synthesis_elapsed_s separately, "
                        "and total/end-to-end; separate formal-verdict/review "
                        "elapsed_s are absent in the trace format (not zero)."),
    }
    for key, prefix in (("record_investigation_elapsed_s_14152", "investigation"),
                        ("record_synthesis_elapsed_s_14152", "synthesis"),
                        ("record_end_to_end_elapsed_s_14152", "end_to_end"),
                        ("record_total_elapsed_s_14152", "total")):
        st = stat(key)
        out[f"{prefix}_elapsed_s_sum"] = st["sum"]
        out[f"{prefix}_elapsed_s_mean"] = st["mean"]
        out[f"{prefix}_elapsed_s_median"] = st["median"]
        out[f"{prefix}_elapsed_s_p95"] = st["p95"]
        out[f"{prefix}_elapsed_available_n"] = avail(key)
    return out


# ---------------------------------------------------------------------------
# Adoption / fusion aggregate and details
# ---------------------------------------------------------------------------

def adoption_summary(rows: List[dict], arm: str) -> dict:
    n = len(rows)
    avail = [r for r in rows if r.get("adoption_audit_available_14152")]
    strong_rows = [r for r in avail if r.get("has_strong_trufor_candidate_14152")]
    strong_adopted_rows = [
        r for r in avail if r.get("strong_trufor_adopted_samples_14152")]
    strong_not_adopted_rows = [
        r for r in avail if int(r.get(
            "strong_trufor_not_adopted_candidates_14152") or 0) > 0]
    rejection_counts = Counter()
    for r in avail:
        for k, v in (r.get("strong_trufor_rejection_class_counts_14152") or {}).items():
            rejection_counts[k] += int(v)
    dual_total = sum(int(r.get("dual_same_region_count_14152") or 0)
                     for r in avail)
    dual_adopted = sum(int(r.get("dual_same_region_adopted_count_14152") or 0)
                       for r in avail)
    pim_events = []
    for r in avail:
        pim_events.extend((r.get("adoption_14152") or {}).get(
            "pim_candidate_events") or [])
    pim_adopted = sum(bool(e.get("adopted_as_tampered")) for e in pim_events)
    pim_improved = sum(bool(e.get("localization_improved_vs_trufor"))
                       for e in pim_events)
    pim_improved_not = sum(
        bool(e.get("localization_improved_vs_trufor")) and not bool(
            e.get("adopted_as_tampered")) for e in pim_events)
    pim_only_events = [e for e in pim_events if e.get("pim_only")]
    pim_only_adopted = sum(bool(e.get("adopted_as_tampered"))
                           for e in pim_only_events)
    pim_reloc_events = [e for e in pim_events if not e.get("pim_only")]
    pim_reloc_adopted = sum(bool(e.get("adopted_as_tampered"))
                            for e in pim_reloc_events)
    pim_nonconfirm_rows = [r for r in avail if r.get(
        "pim_nonconfirmation_downgrade_suspect_14152")]
    pim_nonconfirm_details = []
    for r in pim_nonconfirm_rows:
        pim_nonconfirm_details.extend((r.get("adoption_14152") or {}).get(
            "pim_nonconfirmation_details") or [])
    misref_rows = [r for r in avail if int(
        r.get("misreference_suspect_count_14152") or 0) > 0]
    misref_events = sum(int(r.get("misreference_suspect_count_14152") or 0)
                        for r in avail)
    misref_kind_counts = Counter()
    misref_details = []
    for r in misref_rows:
        mis = (r.get("adoption_14152") or {}).get("misreference") or {}
        misref_details.append({"sample_id": r["sample_id"], **mis})
        for s in mis.get("suspects") or []:
            misref_kind_counts[s.get("kind")] += 1
    low_probe_rows = [r for r in avail if r.get(
        "low_probe_conflict_wording_14152")]
    low_probe_tampered_rows = [r for r in avail if r.get(
        "low_probe_local_tampered_conflict_14152")]
    low_probe_with_tampered_rows = [
        r for r in avail
        if ((r.get("adoption_14152") or {}).get("low_probe") or {}).get(
            "low_probe_with_local_tampered")]
    low_probe_blocks_rows = [
        r for r in avail
        if ((r.get("adoption_14152") or {}).get("low_probe") or {}).get(
            "low_probe_blocks_overall_fake_wording")]
    low_probe_details = []
    for r in avail:
        lp = (r.get("adoption_14152") or {}).get("low_probe") or {}
        if (lp.get("low_probe_conflict_wording") or lp.get(
                "low_probe_with_local_tampered") or
                lp.get("low_probe_local_tampered_label_conflict")):
            low_probe_details.append({"sample_id": r["sample_id"], **lp})
    struct_rows = [r for r in avail if r.get(
        "structure_related_local_fp_14152")]
    struct_details = []
    for r in rows:
        sfp = (r.get("adoption_14152") or {}).get(
            "structure_related_local_fp")
        if sfp:
            struct_details.append(sfp)
    # Strong candidate details
    strong_details = []
    rejection_details = []
    for r in avail:
        adp = r.get("adoption_14152") or {}
        if r.get("has_strong_trufor_candidate_14152"):
            strong_details.append({
                "sample_id": r["sample_id"], "dataset": r.get("dataset"),
                "edited": r.get("edited"), "local_truth": r.get("local_truth"),
                "final_verdict": r.get("verdict"),
                "final_local": r.get("local_manipulation"),
                "candidates": [{
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "trufor_response": c.get("trufor_region_response"),
                    "trufor_reliability": c.get("trufor_region_reliability"),
                    "pim_response": c.get("pim_region_response"),
                    "adopted": c.get("adopted_refined_15151"),
                    "controller_audit_adopted": c.get("adopted_as_tampered"),
                    "excluded_by_visible_structure": c.get(
                        "excluded_by_visible_structure_15151"),
                    "referenced_in_final_text": c.get("referenced_in_final_text"),
                    "outcome_class": c.get("outcome_class"),
                    "rejection_class": c.get("rejection_class"),
                } for c in (adp.get("strong_trufor_candidates") or [])],
            })
        for c in (adp.get("strong_trufor_not_adopted") or []):
            rejection_details.append({
                "sample_id": r["sample_id"], "dataset": r.get("dataset"),
                "edited": r.get("edited"), "local_truth": r.get("local_truth"),
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "trufor_response": c.get("trufor_region_response"),
                "trufor_reliability": c.get("trufor_region_reliability"),
                "pim_response": c.get("pim_region_response"),
                "final_local": r.get("local_manipulation"),
                "rejection_class": c.get("rejection_class"),
                "excluded_by_visible_structure": c.get(
                    "excluded_by_visible_structure_15151"),
                "controller_audit_adopted": c.get("adopted_as_tampered"),
                "discussion_segments": c.get("discussion_segments_raw") or [],
            })
    dual_details = []
    for r in avail:
        for c in ((r.get("adoption_14152") or {}).get(
                "dual_same_region_candidates") or []):
            dual_details.append({
                "sample_id": r["sample_id"], "dataset": r.get("dataset"),
                "edited": r.get("edited"), "local_truth": r.get("local_truth"),
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "trufor_response": c.get("trufor_region_response"),
                "trufor_reliability": c.get("trufor_region_reliability"),
                "pim_response": c.get("pim_region_response"),
                "overlap": c.get("overlap"),
                "adopted": c.get("adopted_dual_refined_14152"),
                "final_local": r.get("local_manipulation"),
                "outcome_class": c.get("outcome_class"),
            })
    pim_called_rows = [r for r in rows if r.get("pim_called_14152")]
    pim_prc_rows = [r for r in rows if r.get("pim_prc_available_14152")]
    return {
        "n": n,
        "adoption_audit_available_n": len(avail),
        "adoption_audit_unavailable_samples": [
            r["sample_id"] for r in rows if not r.get("adoption_audit_available_14152")],
        "pim_called_n": len(pim_called_rows),
        "pim_prc_available_n": len(pim_prc_rows),
        "pim_prc_available_pim_called_n": sum(
            1 for r in pim_called_rows if r.get("pim_prc_available_14152")),
        "pim_prc_unavailable_samples": [
            r["sample_id"] for r in pim_called_rows
            if not r.get("pim_prc_available_14152")],
        "strong_trufor_samples": {
            "edited": sum(bool(r.get("edited")) for r in strong_rows),
            "unedited": sum(not r.get("edited") for r in strong_rows),
            "total": len(strong_rows),
        },
        "strong_trufor_adopted_samples": {
            "edited": sum(bool(r.get("edited")) for r in strong_adopted_rows),
            "unedited": sum(not r.get("edited") for r in strong_adopted_rows),
            "total": len(strong_adopted_rows),
        },
        "strong_trufor_not_adopted_samples": {
            "edited": sum(bool(r.get("edited")) for r in strong_not_adopted_rows),
            "unedited": sum(not r.get("edited") for r in strong_not_adopted_rows),
            "total": len(strong_not_adopted_rows),
        },
        "strong_trufor_samples_n": len(strong_rows),
        "strong_trufor_candidates_total": sum(
            int(r.get("strong_trufor_adopted_candidates_14152") or 0) +
            int(r.get("strong_trufor_not_adopted_candidates_14152") or 0)
            for r in avail),
        "strong_trufor_candidates_adopted": sum(
            int(r.get("strong_trufor_adopted_candidates_14152") or 0)
            for r in avail),
        "strong_trufor_candidates_not_adopted": sum(
            int(r.get("strong_trufor_not_adopted_candidates_14152") or 0)
            for r in avail),
        "strong_trufor_adopted_rate": rate(
            sum(int(r.get("strong_trufor_adopted_candidates_14152") or 0)
                for r in avail),
            sum(int(r.get("strong_trufor_adopted_candidates_14152") or 0) +
                int(r.get("strong_trufor_not_adopted_candidates_14152") or 0)
                for r in avail)),
        "strong_trufor_rejection_class_counts": dict(rejection_counts),
        "dual_same_region_candidates": dual_total,
        "dual_same_region_adopted": dual_adopted,
        "dual_same_region_adoption_rate": rate(dual_adopted, dual_total),
        "pim_new_candidate_events": len(pim_events),
        "pim_new_candidate_adopted": pim_adopted,
        "pim_new_candidate_not_adopted": len(pim_events) - pim_adopted,
        "pim_only_events": len(pim_only_events),
        "pim_only_adopted": pim_only_adopted,
        "pim_relocalized_events": len(pim_reloc_events),
        "pim_relocalized_adopted": pim_reloc_adopted,
        "pim_localization_improved": pim_improved,
        "pim_localization_improved_not_adopted": pim_improved_not,
        "pim_nonconfirmation_downgrade_suspects": len(pim_nonconfirm_rows),
        "pim_nonconfirmation_downgrade_samples": [
            r["sample_id"] for r in pim_nonconfirm_rows],
        "misreference_suspect_samples": len(misref_rows),
        "misreference_suspect_samples_list": [
            r["sample_id"] for r in misref_rows],
        "misreference_suspect_events": misref_events,
        "misreference_kind_counts": dict(misref_kind_counts),
        "low_probe_conflict_wording_samples": len(low_probe_rows),
        "low_probe_conflict_wording_samples_list": [
            r["sample_id"] for r in low_probe_rows],
        "low_probe_local_tampered_conflict_samples": len(low_probe_tampered_rows),
        "low_probe_local_tampered_conflict_samples_list": [
            r["sample_id"] for r in low_probe_tampered_rows],
        "low_probe_with_local_tampered_samples": len(low_probe_with_tampered_rows),
        "low_probe_with_local_tampered_samples_list": [
            r["sample_id"] for r in low_probe_with_tampered_rows],
        "low_probe_blocks_overall_fake_wording_samples": len(low_probe_blocks_rows),
        "low_probe_blocks_overall_fake_wording_samples_list": [
            r["sample_id"] for r in low_probe_blocks_rows],
        "structure_related_local_fp_samples": len(struct_rows),
        "structure_related_local_fp_samples_list": [
            r["sample_id"] for r in struct_rows],
        "local_fp_unedited_total": sum(
            1 for r in rows if (not r.get("edited")) and
            r.get("local_manipulation") == "Tampered"),
        "details": {
            "strong_trufor_by_sample": strong_details,
            "strong_trufor_rejections": rejection_details,
            "dual_same_region": dual_details,
            "pim_new_or_relocalized_candidates": pim_events,
            "pim_nonconfirmation_downgrade_details": pim_nonconfirm_details,
            "misreference_suspects": misref_details,
            "low_probe_details": low_probe_details,
            "structure_related_local_fp": struct_details,
        },
    }


# ---------------------------------------------------------------------------
# Unified text-action audit
# ---------------------------------------------------------------------------

def unified_audit_for(recs: List[dict], traces: List[dict], arm: str,
                      label: str) -> dict:
    n = len(recs)
    avail = sum(
        1 for r in recs
        if (r.get("phase_turn_records") or
            (r.get("phase_protocol") or {}).get("turn_records")))
    if arm == "A" or avail == 0:
        return {
            "arm": arm, "label": label, "n": n,
            "available": False,
            "available_records_n": avail,
            "note": ("A §14.141 main records predate separated phases/finish_investigation "
                     "and contain no phase_turn_records; five-category unified audit "
                     "is not comparable (missing, not zero)."),
        }
    res = _AUDIT.audit_records(recs, traces)
    counts = res["counts"]
    strict_total = sum(counts.get(k, 0) for k in (
        "negated_called_tool", "continue_needed_but_finished",
        "sufficient_but_called_without_new_need",
        "measured_tool_reported_uncalled"))
    return {
        "arm": arm, "label": label, "n": n,
        "available": True,
        "available_records_n": avail,
        "complete": avail == n,
        "counts": counts,
        "strict_total": strict_total,
        "planning_total": counts.get("planning_tool_mismatch", 0),
        "total_events": res["total_events"],
        "samples_by_category": res["samples_by_category"],
        "rows": [{"sample_id": r["sample_id"], "events": r["events"],
                  "counts": r["counts"]}
                 for r in res["rows"] if r["events"]],
    }


# ---------------------------------------------------------------------------
# Three-arm transitions
# ---------------------------------------------------------------------------

def _transition_for_dim(left: Dict[str, dict], right: Dict[str, dict],
                        ids: List[str], dim: str) -> dict:
    key_out = "overall_outcome" if dim == "overall" else "local_outcome"
    matrix = Counter()
    samples = defaultdict(list)
    for sid in ids:
        a, b = left[sid], right[sid]
        s1, s2 = a.get(key_out), b.get(key_out)
        k = f"{s1}->{s2}"
        matrix[k] += 1
        samples[k].append(sid)
    def cnt(src, dst):
        return matrix.get(f"{src}->{dst}", 0)
    changed_labels = []
    for sid in ids:
        a, b = left[sid], right[sid]
        if dim == "overall":
            la, lb = a.get("verdict"), b.get("verdict")
        else:
            la, lb = a.get("local_manipulation"), b.get("local_manipulation")
        if la != lb:
            changed_labels.append({
                "sample_id": sid, "from": la, "to": lb,
                "from_outcome": a.get(key_out), "to_outcome": b.get(key_out)})
    return {
        "dimension": dim,
        "n": len(ids),
        "matrix": dict(matrix),
        "corrected_wrong_to_correct_n": cnt("wrong", "correct"),
        "corrected_abstain_to_correct_n": cnt("abstain", "correct"),
        "corrected_any_to_correct_n": cnt("wrong", "correct") + cnt("abstain", "correct"),
        "worsened_correct_to_wrong_n": cnt("correct", "wrong"),
        "worsened_correct_to_abstain_n": cnt("correct", "abstain"),
        "worsened_any_from_correct_n": (cnt("correct", "wrong") +
                                         cnt("correct", "abstain")),
        "abstain_to_wrong_n": cnt("abstain", "wrong"),
        "wrong_to_abstain_n": cnt("wrong", "abstain"),
        "unchanged_correct_n": cnt("correct", "correct"),
        "unchanged_wrong_n": cnt("wrong", "wrong"),
        "unchanged_abstain_n": cnt("abstain", "abstain"),
        "unchanged_total_n": (cnt("correct", "correct") + cnt("wrong", "wrong") +
                              cnt("abstain", "abstain")),
        "samples_by_transition": dict(samples),
        "label_changed_n": len(changed_labels),
        "label_changed_samples": changed_labels,
    }


def transition_summary(left: Dict[str, dict], right: Dict[str, dict],
                       ids: List[str]) -> dict:
    out = {}
    for dim in ("overall", "local"):
        out[dim] = _transition_for_dim(left, right, ids, dim)
    both_matrix = Counter()
    both_samples = defaultdict(list)
    for sid in ids:
        a, b = left[sid], right[sid]
        k = f"{bool(a.get('both_correct'))}->{bool(b.get('both_correct'))}"
        both_matrix[k] += 1
        both_samples[k].append(sid)
    out["both"] = {
        "n": len(ids),
        "matrix": dict(both_matrix),
        "improved_false_to_true_n": both_matrix.get("False->True", 0),
        "regressed_true_to_false_n": both_matrix.get("True->False", 0),
        "unchanged_true_n": both_matrix.get("True->True", 0),
        "unchanged_false_n": both_matrix.get("False->False", 0),
        "improved_samples": both_samples.get("False->True", []),
        "regressed_samples": both_samples.get("True->False", []),
    }
    return out


def mcnemar_pair(left: Dict[str, dict], right: Dict[str, dict],
                 ids: List[str]) -> dict:
    out = {}
    for key, fn in (
            ("overall_correct", lambda r: bool(r.get("overall_correct"))),
            ("local_correct", lambda r: bool(r.get("local_correct"))),
            ("both_correct", lambda r: bool(r.get("both_correct")))):
        b = sum(1 for sid in ids if fn(left[sid]) and not fn(right[sid]))
        c = sum(1 for sid in ids if not fn(left[sid]) and fn(right[sid]))
        p = a149._mcnemar_exact(b, c)
        out[key] = {**p, "left_correct_n": sum(fn(left[sid]) for sid in ids),
                    "right_correct_n": sum(fn(right[sid]) for sid in ids)}
    return out


# ---------------------------------------------------------------------------
# Persistence helpers / per-image / cases
# ---------------------------------------------------------------------------

def _arm_per_image(arm: str, r: dict, rec: dict) -> dict:
    adp = r.get("adoption_14152") or {}
    cands = adp.get("candidate_records") or []
    strong_c = [c for c in cands
                if ((c.get("per_source_strength") or {}).get("trufor") or {}).get(
                    "strong_candidate")]
    pred_bbox = (r.get("pred_bbox")
                 or ((r.get("suspicious_regions") or [{}])[0].get("bbox")
                     if (r.get("suspicious_regions") or []) else None))
    hit = bool(r.get("edited") and
               float(r.get("iou_pixel") or 0.0) >= 0.1)
    return {
        "verdict": r.get("verdict"),
        "local": r.get("local_manipulation"),
        "overall_outcome": r.get("overall_outcome"),
        "local_outcome": r.get("local_outcome"),
        "overall_correct": bool(r.get("overall_correct")),
        "local_correct": bool(r.get("local_correct")),
        "both_correct": bool(r.get("both_correct")),
        "first_tool": r.get("first_tool"),
        "order": " > ".join(r.get("executed_order") or []),
        "executed_order": list(r.get("executed_order") or []),
        "expert_calls": r.get("expert_calls"),
        "model_turns": r.get("model_turns"),
        "pim_called": bool(r.get("pim_called_14152")),
        "pim_evidence_count": r.get("pim_evidence_count_14152"),
        "adoption_available": bool(r.get("adoption_audit_available_14152")),
        "candidate_count": len(cands),
        "strong_trufor_candidate_ids": [
            c.get("candidate_id") for c in strong_c],
        "strong_trufor_adopted_count": int(
            r.get("strong_trufor_adopted_candidates_14152") or 0),
        "strong_trufor_not_adopted_count": int(
            r.get("strong_trufor_not_adopted_candidates_14152") or 0),
        "strong_trufor_rejection_classes": r.get(
            "strong_trufor_rejection_class_counts_14152") or {},
        "dual_same_region_count": int(
            r.get("dual_same_region_count_14152") or 0),
        "dual_same_region_adopted_count": int(
            r.get("dual_same_region_adopted_count_14152") or 0),
        "pim_new_candidate_events": int(
            r.get("pim_new_candidate_events_14152") or 0),
        "pim_new_candidate_adopted": int(
            r.get("pim_new_candidate_adopted_14152") or 0),
        "pim_localization_improved": int(
            r.get("pim_localization_improved_14152") or 0),
        "pim_nonconfirmation_downgrade_suspect": bool(
            r.get("pim_nonconfirmation_downgrade_suspect_14152")),
        "misreference_suspect_count": int(
            r.get("misreference_suspect_count_14152") or 0),
        "low_probe_conflict_wording": bool(
            r.get("low_probe_conflict_wording_14152")),
        "structure_related_local_fp": bool(
            r.get("structure_related_local_fp_14152")),
        "pred_bbox": pred_bbox,
        "suspicious_regions": r.get("suspicious_regions"),
        "iou_bbox": r.get("iou_bbox"),
        "iou_pixel": r.get("iou_pixel"),
        "localization_hit_pixel_ge_0.1": hit,
        "abstention_reason_overall": r.get("abstention_reason_overall_14152"),
        "abstention_reason_local": r.get("abstention_reason_local_14152"),
        "abstention_kind_overall": r.get("abstention_kind_overall_14152"),
        "abstention_kind_local": r.get("abstention_kind_local_14152"),
        "abstention_fields_available": bool(
            r.get("abstention_fields_available_14152")),
        "end_to_end_elapsed_s": r.get("record_end_to_end_elapsed_s_14152"),
        "investigation_elapsed_s": r.get(
            "record_investigation_elapsed_s_14152"),
        "synthesis_elapsed_s": r.get("record_synthesis_elapsed_s_14152"),
        "input_tokens": r.get("record_input_tokens_14152"),
        "generated_tokens": r.get("record_generated_tokens_14152"),
        "peak_vram_gb": r.get("record_peak_vram_gb_14152"),
        "verdict_validation_failed": bool(
            r.get("verdict_validation_failed_flag_14152")),
        "synthesis_status": r.get("record_synthesis_status_14152"),
        "trace_path": rec.get("trace_path"),
    }


def _candidate_rows_all(arm: str, rows: List[dict]) -> List[dict]:
    out = []
    for r in rows:
        for c in ((r.get("adoption_14152") or {}).get(
                "candidate_records") or []):
            ps = c.get("per_source_strength") or {}
            tf_s = ps.get("trufor") or {}
            pim_s = ps.get("pim") or {}
            out.append({
                "arm": arm,
                "sample_id": r["sample_id"],
                "dataset": r.get("dataset"),
                "group": r.get("group"),
                "class": r.get("class"),
                "label": r.get("label"),
                "local_truth": r.get("local_truth"),
                "edited": r.get("edited"),
                "new_group": r.get("source_group_14152"),
                "batch": r.get("batch_14152"),
                "candidate_id": c.get("candidate_id"),
                "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                "area_fraction": c.get("area_fraction"),
                "expert_sources": c.get("expert_sources"),
                "trufor_region_response": c.get("trufor_region_response"),
                "trufor_region_reliability": c.get("trufor_region_reliability"),
                "pim_region_response": c.get("pim_region_response"),
                "strong_trufor": tf_s.get("strong_candidate"),
                "strong_pim": pim_s.get("strong_candidate"),
                "is_strong_candidate": c.get("is_strong_candidate"),
                "two_local_experts_same_region_support": c.get(
                    "two_local_experts_same_region_support"),
                "overlap_mask_iou": (c.get("overlap") or {}).get("mask_iou")
                if isinstance(c.get("overlap"), dict) else None,
                "final_overall_verdict": c.get("final_overall_verdict"),
                "final_local_manipulation": c.get("final_local_manipulation"),
                "adopted_as_tampered_refined": c.get("adopted_refined_15151"),
                "controller_audit_adopted_as_tampered": c.get(
                    "adopted_as_tampered"),
                "cited_by_final_bbox": c.get("cited_by_final_bbox_15151"),
                "excluded_by_visible_structure": c.get(
                    "excluded_by_visible_structure_15151"),
                "referenced_in_final_text": c.get("referenced_in_final_text"),
                "outcome_class": c.get("outcome_class"),
                "rejection_class_if_strong_trufor_not_adopted": c.get(
                    "rejection_class"),
            })
    # annotate PIM events
    event_by_key = {}
    for r in rows:
        for e in ((r.get("adoption_14152") or {}).get(
                "pim_candidate_events") or []):
            event_by_key[(r["sample_id"], e.get("candidate_id"))] = e
    for row in out:
        e = event_by_key.get((row["sample_id"], row["candidate_id"])) or {}
        row.update({
            "pim_event_introduced_by": e.get("introduced_by"),
            "pim_event_pim_only": e.get("pim_only"),
            "pim_event_pim_trufor_bbox_iou": e.get("pim_trufor_bbox_iou"),
            "pim_event_area_ratio": e.get("pim_to_trufor_area_ratio"),
            "pim_event_adopted": e.get("adopted_as_tampered"),
            "pim_event_localization_improved": e.get(
                "localization_improved_vs_trufor"),
            "pim_event_pim_bbox_gt_mask_iou": e.get("pim_bbox_gt_mask_iou"),
            "pim_event_trufor_bbox_gt_mask_iou": e.get(
                "trufor_bbox_gt_mask_iou"),
        })
    return out


def _case_payload(sample, rows_arm, rec_map, reason, arms=("A", "B", "C")):
    sid = sample["sample_id"]
    out = {
        "sample_id": sid, "dataset": sample.get("dataset"),
        "group": sample.get("group"), "class": sample.get("class"),
        "label": sample.get("label"),
        "local_truth": "Tampered" if sample.get("mask_path") else "Not tampered",
        "edited": bool(sample.get("mask_path")),
        "reason": reason,
        "arms": {},
    }
    for arm in arms:
        r = rows_arm[arm][sid]
        rec = rec_map[arm].get(sid) or {}
        adp = r.get("adoption_14152") or {}
        out["arms"][arm] = {
            "verdict": r.get("verdict"),
            "local_manipulation": r.get("local_manipulation"),
            "overall_outcome": r.get("overall_outcome"),
            "local_outcome": r.get("local_outcome"),
            "overall_correct": bool(r.get("overall_correct")),
            "local_correct": bool(r.get("local_correct")),
            "both_correct": bool(r.get("both_correct")),
            "first_tool": r.get("first_tool"),
            "executed_order": r.get("executed_order"),
            "expert_calls": r.get("expert_calls"),
            "model_turns": r.get("model_turns"),
            "pim_called": bool(r.get("pim_called_14152")),
            "first_planning_fields": r.get("first_planning_fields_14152"),
            "first_specific_local_suspicion": bool(
                r.get("first_specific_local_suspicion_14152")),
            "first_anomalies_kind": (r.get("first_anomalies_info_14152") or {}).get("kind"),
            "first_region_kind": (r.get("first_region_info_14152") or {}).get("kind"),
            "iou_bbox": r.get("iou_bbox"), "iou_pixel": r.get("iou_pixel"),
            "suspicious_regions": r.get("suspicious_regions"),
            "adoption": {
                "available": bool(r.get("adoption_audit_available_14152")),
                "strong_trufor_adopted_count": int(
                    r.get("strong_trufor_adopted_candidates_14152") or 0),
                "strong_trufor_not_adopted_count": int(
                    r.get("strong_trufor_not_adopted_candidates_14152") or 0),
                "strong_trufor_rejection_classes": r.get(
                    "strong_trufor_rejection_class_counts_14152") or {},
                "dual_same_region_count": int(
                    r.get("dual_same_region_count_14152") or 0),
                "dual_same_region_adopted_count": int(
                    r.get("dual_same_region_adopted_count_14152") or 0),
                "pim_new_candidate_events": int(
                    r.get("pim_new_candidate_events_14152") or 0),
                "pim_new_candidate_adopted": int(
                    r.get("pim_new_candidate_adopted_14152") or 0),
                "pim_localization_improved": int(
                    r.get("pim_localization_improved_14152") or 0),
                "pim_nonconfirmation_downgrade_suspect": bool(
                    r.get("pim_nonconfirmation_downgrade_suspect_14152")),
                "misreference_suspect_count": int(
                    r.get("misreference_suspect_count_14152") or 0),
                "low_probe_conflict_wording": bool(
                    r.get("low_probe_conflict_wording_14152")),
            },
            "abstention_reason_overall": r.get(
                "abstention_reason_overall_14152"),
            "abstention_reason_local": r.get("abstention_reason_local_14152"),
            "final_clean_text": adp.get("final_clean_text"),
            "trace_path": rec.get("trace_path"),
            "adoption_details": {
                "strong_trufor_not_adopted": [
                    {k: c.get(k) for k in (
                        "candidate_id", "bbox_normalized_1000",
                        "trufor_region_response", "trufor_region_reliability",
                        "pim_region_response", "rejection_class",
                        "excluded_by_visible_structure_15151",
                        "discussion_segments_raw")}
                    for c in (adp.get("strong_trufor_not_adopted") or [])],
                "pim_candidate_events": adp.get("pim_candidate_events") or [],
                "pim_nonconfirmation_details": adp.get(
                    "pim_nonconfirmation_details") or [],
                "misreference": adp.get("misreference") or {},
                "low_probe": adp.get("low_probe") or {},
                "structure_related_local_fp": adp.get(
                    "structure_related_local_fp"),
            },
        }
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    COMBINED.mkdir(parents=True, exist_ok=True)
    data = load_all()
    cov = data["coverage"]
    missing = [k for k in ("missing_c", "missing_b", "missing_a") if cov.get(k)]
    if missing or cov["n_c_records"] != 60 or cov["n_b_records"] != 60 or cov["n_a_records"] != 60:
        print("COVERAGE ERROR", cov)
        return 2
    prov = verify_provenance(data)
    # ratings from §14.148 (only old16 was human-rated)
    rating_map = {}
    if NECESSITY_FIRSTCALL.exists():
        for row in load_json(NECESSITY_FIRSTCALL).get("rows") or []:
            rating_map[row["sample_id"]] = row.get("triage")
    # batch maps
    c_batch = dict(data["c_batch_map"])
    b_batch = {}
    for b in (1, 2):
        p = EXP149 / "runs" / f"batch{b}" / "records.json"
        if p.exists():
            for rec in load_json(p):
                b_batch[rec["sample_id"]] = f"batch{b}"
    rows_arm = {"A": {}, "B": {}, "C": {}}
    rec_map = {"A": data["a_map"], "B": data["b_map"], "C": data["c_map"]}
    for sid in data["ids60"]:
        sample = data["smap"][sid]
        stratum = "old16" if sid in data["old16_ids"] else "rest44"
        for arm, rmap in rec_map.items():
            rec = rmap[sid]
            if arm == "C":
                batch = "old16_14151" if stratum == "old16" else c_batch.get(sid)
            elif arm == "B":
                batch = "old16_14149" if stratum == "old16" else b_batch.get(sid)
            else:
                batch = f"main60_{rec.get('batch', '')}"
            row = enrich_row_14152(rec, sample, arm,
                                   stratum + "_" + ("14151" if arm == "C"
                                                   else ("14149" if arm == "B" else "14141")),
                                   batch)
            row["first_call_rating_14152"] = rating_map.get(sid)
            row["first_call_rating_14148"] = rating_map.get(sid)
            rows_arm[arm][sid] = row
    rows_list_arm = {arm: [rows_arm[arm][sid] for sid in data["ids60"]]
                     for arm in ("A", "B", "C")}
    strata = {"old16": data["old16_ids"],
              "rest44": data["rest44_ids"],
              "full60": data["ids60"]}

    # Metrics: arm x stratum
    summary_arms = {}
    by_dataset = {}
    by_label = {}
    by_local = {}
    for arm in ("A", "B", "C"):
        summary_arms[arm] = {}
        by_dataset[arm] = {}
        by_label[arm] = {}
        by_local[arm] = {}
        for stratum, ids in strata.items():
            rows = [rows_arm[arm][sid] for sid in ids]
            dm = detection_metrics(rows)
            bm = basic_behavior_metrics(rows)
            am = autonomy_metrics_14152(rows, arm)
            sm = stability_cost_metrics(rows, arm)
            adp = adoption_summary(rows, arm)
            adp_view = {k: v for k, v in adp.items() if k != "details"}
            summary_arms[arm][stratum] = {
                "detection": dm, "basic_behavior": bm,
                "autonomy": am, "stability_cost": sm,
                "adoption": adp_view,
            }
            by_dataset[arm][stratum] = {}
            by_label[arm][stratum] = {}
            by_local[arm][stratum] = {}
            for ds in sorted({r["dataset"] for r in rows}):
                sub = [r for r in rows if r["dataset"] == ds]
                by_dataset[arm][stratum][ds] = {
                    "n": len(sub),
                    "detection": detection_metrics(sub),
                    "basic_behavior": basic_behavior_metrics(sub),
                    "adoption_strong_trufor_samples_n": sum(
                        bool(r.get("has_strong_trufor_candidate_14152"))
                        for r in sub),
                    "pim_called_n": sum(bool(r.get("pim_called_14152"))
                                        for r in sub),
                }
            for lab in ("Real", "Fake"):
                sub = [r for r in rows if r["label"] == lab]
                by_label[arm][stratum][lab] = {
                    "n": len(sub), "detection": detection_metrics(sub)}
            for lt in ("Tampered", "Not tampered"):
                sub = [r for r in rows
                       if r["local_truth"] == lt]
                by_local[arm][stratum][lt] = {
                    "n": len(sub), "detection": detection_metrics(sub)}

    # Unified audit (B/C only; A unavailable)
    audit_summary = {}
    audit_full = {}
    for arm in ("A", "B", "C"):
        audit_summary[arm] = {}
        recs_all = rec_map[arm]
        traces_all = []
        for sid in data["ids60"]:
            rec = recs_all[sid]
            tp = rec.get("trace_path")
            p = (ROOT / tp) if tp and not str(tp).startswith("/") else Path(tp or "")
            traces_all.append(load_json(p) if tp and p.exists() else {})
        for stratum, ids in strata.items():
            recs_sub = [recs_all[sid] for sid in ids]
            traces_sub = [load_json(ROOT / recs_all[sid]["trace_path"])
                          if recs_all[sid].get("trace_path") and
                          (ROOT / recs_all[sid]["trace_path"]).exists() else {}
                          for sid in ids]
            res = unified_audit_for(recs_sub, traces_sub, arm,
                                    f"{arm}_{stratum}")
            audit_summary[arm][stratum] = {k: v for k, v in res.items()
                                           if k != "rows"}
            if stratum == "full60":
                audit_full[arm] = res
    # Transitions & paired tests
    transitions = {}
    for pair, l_arm, r_arm in (("A_to_C", "A", "C"), ("B_to_C", "B", "C")):
        transitions[pair] = {}
        for stratum, ids in strata.items():
            transitions[pair][stratum] = transition_summary(
                rows_arm[l_arm], rows_arm[r_arm], ids)
    paired_tests = {}
    for pair, l_arm, r_arm in (("A_to_C", "A", "C"), ("B_to_C", "B", "C")):
        paired_tests[pair] = {}
        for stratum, ids in strata.items():
            paired_tests[pair][stratum] = mcnemar_pair(
                rows_arm[l_arm], rows_arm[r_arm], ids)

    # Adoption details (full60 for each arm) and availability
    adoption_details = {}
    for arm in ("A", "B", "C"):
        full_rows = [rows_arm[arm][sid] for sid in data["ids60"]]
        ad = adoption_summary(full_rows, arm)
        adoption_details[arm] = {
            "metrics": {k: v for k, v in ad.items() if k != "details"},
            "details": ad["details"],
        }
    (OUT / "adoption_cases.json").write_text(
        json.dumps(adoption_details, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "unified_text_action_audit.json").write_text(
        json.dumps({"summary": audit_summary,
                    "full60_events": {arm: audit_full.get(arm) for arm in
                                      ("B", "C")}},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Combined 60 files
    (COMBINED / "records_60.json").write_text(
        json.dumps(data["c_combined"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (COMBINED / "records_60.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False)
                  for r in data["c_combined"]) + "\n", encoding="utf-8")
    (COMBINED / "samples_60.json").write_text(
        json.dumps(load_json(S60), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    trace_index = [{
        "sample_id": sid,
        "new_group": ("old16_14151_reused" if sid in data["old16_ids"]
                      else "rest44_14152_new"),
        "batch": ("old16_14151" if sid in data["old16_ids"]
                  else c_batch.get(sid)),
        "trace_path": data["c_map"][sid].get("trace_path"),
        "exists": bool((ROOT / (data["c_map"][sid].get("trace_path") or "")).exists()),
    } for sid in data["ids60"]]
    (COMBINED / "trace_index.json").write_text(
        json.dumps(trace_index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "run_provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Per-image 60 three-arm JSON + CSV
    per_image = []
    for sid in data["ids60"]:
        sample = data["smap"][sid]
        rA, rB, rC = (rows_arm[a][sid] for a in ("A", "B", "C"))
        item = {
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "class": sample.get("class"),
            "label": sample.get("label"),
            "local_truth": "Tampered" if sample.get("mask_path") else "Not tampered",
            "edited": bool(sample.get("mask_path")),
            "new_group": ("old16" if sid in data["old16_ids"] else "rest44"),
            "batch_c": ("old16_14151" if sid in data["old16_ids"]
                        else c_batch.get(sid)),
            "batch_b": ("old16_14149" if sid in data["old16_ids"]
                        else b_batch.get(sid)),
        }
        for arm, r, rec in (("A", rA, data["a_map"][sid]),
                            ("B", rB, data["b_map"][sid]),
                            ("C", rC, data["c_map"][sid])):
            pi = _arm_per_image(arm, r, rec)
            for k, v in pi.items():
                item[f"{arm}_{k}"] = v
        for pair, l_arm, r_arm in (("A_to_C", "A", "C"), ("B_to_C", "B", "C")):
            la, rb = rows_arm[l_arm][sid], rows_arm[r_arm][sid]
            item[f"{pair}_overall_outcome"] = f"{la.get('overall_outcome')}->{rb.get('overall_outcome')}"
            item[f"{pair}_local_outcome"] = f"{la.get('local_outcome')}->{rb.get('local_outcome')}"
            item[f"{pair}_verdict"] = f"{la.get('verdict')}->{rb.get('verdict')}"
            item[f"{pair}_local_manipulation"] = (
                f"{la.get('local_manipulation')}->{rb.get('local_manipulation')}")
        per_image.append(item)
    (OUT / "per_image_60_three_arm.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (OUT / "per_image_60_three_arm.csv").open(
            "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_image[0].keys()),
                           extrasaction="ignore")
        w.writeheader()
        for row in per_image:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (list, dict)) else v)
                        for k, v in row.items()})

    # Candidate adoption table (all arms)
    candidate_rows = []
    for arm in ("A", "B", "C"):
        candidate_rows.extend(_candidate_rows_all(
            arm, [rows_arm[arm][sid] for sid in data["ids60"]]))
    (OUT / "candidate_adoption_table.json").write_text(
        json.dumps(candidate_rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    if candidate_rows:
        with (OUT / "candidate_adoption_table.csv").open(
                "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(candidate_rows[0].keys()),
                               extrasaction="ignore")
            w.writeheader()
            for row in candidate_rows:
                w.writerow({k: (json.dumps(v, ensure_ascii=False)
                                if isinstance(v, (list, dict)) else v)
                            for k, v in row.items()})

    # Selected cases: old16 focus + changed/special rest44
    focus_ids = list(data["old16_ids"])
    special = set()
    for pair in ("A_to_C", "B_to_C"):
        tr = transitions[pair]["full60"]
        for dim in ("overall", "local"):
            for k in ("corrected_wrong_to_correct_n", "worsened_correct_to_wrong_n",
                      "corrected_abstain_to_correct_n",
                      "worsened_correct_to_abstain_n"):
                pass
            for s in (tr[dim].get("label_changed_samples") or []):
                special.add(s["sample_id"])
        special.update(tr["both"].get("improved_samples") or [])
        special.update(tr["both"].get("regressed_samples") or [])
    for arm in ("A", "B", "C"):
        for sid in data["ids60"]:
            r = rows_arm[arm][sid]
            if r.get("strong_trufor_adopted_samples_14152") or \
                    int(r.get("strong_trufor_not_adopted_candidates_14152") or 0) > 0 or \
                    int(r.get("pim_localization_improved_14152") or 0) > 0 or \
                    r.get("pim_nonconfirmation_downgrade_suspect_14152") or \
                    int(r.get("misreference_suspect_count_14152") or 0) > 0 or \
                    r.get("low_probe_conflict_wording_14152") or \
                    r.get("structure_related_local_fp_14152"):
                if sid not in data["old16_ids"]:
                    special.add(sid)
    selected_ids = focus_ids + [sid for sid in data["ids60"]
                                if sid in special and sid not in focus_ids]
    cases = []
    for sid in selected_ids:
        reasons = []
        if sid in data["old16_ids"]:
            reasons.append("原16代表样本（复用 §14.151 / 历史对照）")
        if sid in special:
            reasons.append("变化/采纳/融合/误报/审计重点")
        cases.append(_case_payload(data["smap"][sid], rows_arm, rec_map,
                                   "; ".join(reasons), ("A", "B", "C")))
    (OUT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "schema": "deep_dual_14152_full60_three_arm_summary/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "coverage": cov,
        "provenance": prov,
        "arms": {
            "A": "§14.141 formal main full60 (reused)",
            "B": "§14.149 dual-target full60 (reused)",
            "C": "§14.152 §14.151 runtime full60 (old16 reused + rest44 new)",
        },
        "strata": {"old16": len(data["old16_ids"]),
                   "rest44": len(data["rest44_ids"]), "full60": 60},
        "metrics": summary_arms,
        "by_dataset": by_dataset,
        "by_label": by_label,
        "by_local": by_local,
        "unified_text_action_audit": audit_summary,
        "transitions": transitions,
        "paired_tests": paired_tests,
        "adoption_full60_metrics": {
            arm: adoption_details[arm]["metrics"] for arm in ("A", "B", "C")},
        "availability": {
            "A_first_verdict_separated_phase_fields": False,
            "B_C_first_verdict_separated_phase_fields": True,
            "A_last_check_retest_phase_fields": False,
            "B_C_last_check_retest_phase_fields": True,
            "A_abstention_reason_fields": sum(
                1 for sid in data["ids60"]
                if rows_arm["A"][sid].get("abstention_fields_available_14152")),
            "B_abstention_reason_fields": sum(
                1 for sid in data["ids60"]
                if rows_arm["B"][sid].get("abstention_fields_available_14152")),
            "C_abstention_reason_fields": sum(
                1 for sid in data["ids60"]
                if rows_arm["C"][sid].get("abstention_fields_available_14152")),
            "formal_verdict_elapsed_available": {
                arm: summary_arms[arm]["full60"]["stability_cost"][
                    "formal_verdict_elapsed_available_n"] for arm in "ABC"},
            "review_elapsed_available": {
                arm: summary_arms[arm]["full60"]["stability_cost"][
                    "review_elapsed_available_n"] for arm in "ABC"},
            "unified_five_category_audit_available": {
                arm: audit_summary[arm]["full60"].get("available")
                for arm in "ABC"},
        },
        "per_image_count": len(per_image),
        "candidate_rows_count": len(candidate_rows),
        "cases_count": len(cases),
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    # Render report and cases.md
    rep = _load("analyze_deep_dual_14152_report",
                "scripts/analyze_deep_dual_14152_report.py")
    rep.OUT = OUT
    rep.render_all(data, summary, per_image, cases, rows_arm)
    print("analysis done:", OUT / "report.md")
    print(json.dumps({
        "coverage": cov,
        "C_full60": {k: summary_arms["C"]["full60"]["detection"].get(k)
                     for k in ("overall_correct", "overall_accuracy",
                               "overall_balanced_accuracy", "local_correct",
                               "edited_tampered_detected", "unedited_local_fp",
                               "both_correct", "iou_bbox_mean_edited",
                               "iou_pixel_mean_edited")},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
