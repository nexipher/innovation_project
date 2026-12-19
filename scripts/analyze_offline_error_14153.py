#!/usr/bin/env python3
"""§14.153 offline error analysis on §14.152 full-60 results.

Read-only analysis of existing records/traces/evidence tokens/original-image
references.  Never imports the runtime controller for execution and never
modifies prompts, experts, labels or the dataset.
"""
from __future__ import annotations

import csv
import glob
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "offline_analysis_14153_20261219"
ANALYSIS = OUT / "analysis"
C_RECORDS = ROOT / "sft_data/deep_dual_investigation_14152_20261219/combined_60/records_60.json"
C_TRACE_INDEX = ROOT / "sft_data/deep_dual_investigation_14152_20261219/combined_60/trace_index.json"
B_RECORDS = ROOT / "sft_data/deep_dual_investigation_14149_20261219/combined_60/records_60.json"
A_RECORDS_GLOB = ROOT / "sft_data/deep_review_independent_synthesis_14141_20261215/full60/*/records.json"
SAMPLES = ROOT / "sft_data/deep_dual_investigation_14152_20261219/combined_60/samples_60.json"
C_AUDIT_EVENTS = ROOT / "sft_data/deep_dual_investigation_14152_20261219/analysis/unified_text_action_audit.json"

_SPEC = importlib.util.spec_from_file_location(
    "text_action_audit_14151_offline",
    ROOT / "scripts" / "text_action_audit_14151.py")
AUDIT = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(AUDIT)  # type: ignore[union-attr]


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def write_csv(path: Path, rows: List[dict], fields: Optional[List[str]] = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        seen = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    fields.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields or ["sample_id"],
                           extrasaction="ignore")
        w.writeheader()
        for row in rows:
            flat = {}
            for k, v in row.items():
                flat[k] = json.dumps(v, ensure_ascii=False) if isinstance(
                    v, (dict, list)) else v
            w.writerow(flat)


def write_fp8_per_image_csv(fp_cards: Dict[str, dict],
                            order: Optional[List[str]] = None) -> List[dict]:
    """Export every FP card to CSV (one row per sample).

    §14.154 fix: the original literal used an outer-loop `sid` without a
    comprehension, so only the last FP sample was written.  This helper keeps
    the CSV in lockstep with `fp8_analysis.json`.
    """
    ids = list(order or fp_cards.keys())
    rows = []
    for sid in ids:
        card = fp_cards[sid]
        rows.append({
            "sample_id": sid,
            "dataset": card["dataset"],
            "group": card["group"],
            "label": card["label"],
            "local_truth": card["local_truth"],
            "image_path": card["image_path"],
            "first_tool": card["first_tool"],
            "order": card["order"],
            "expert_calls": card["expert_calls"],
            "model_turns": card["model_turns"],
            "final_verdict": card["final_verdict"],
            "final_local": card["final_local"],
            "final_bbox": card["final_bbox"],
            "adoption_turn": card["adoption_turn"],
            "A_verdict_local": f"{card['arms']['A']['verdict']}/{card['arms']['A']['local']}",
            "B_verdict_local": f"{card['arms']['B']['verdict']}/{card['arms']['B']['local']}",
            "C_verdict_local": f"{card['arms']['C']['verdict']}/{card['arms']['C']['local']}",
            "A_order": card["arms"]["A"]["order"],
            "B_order": card["arms"]["B"]["order"],
            "C_order": card["arms"]["C"]["order"],
            "response_source": card["curated"]["response_source"],
            "model_issue": card["curated"]["model_issue"],
            "ab_summary": card["curated"]["ab_summary"],
            "positive_pair_ids": [
                item["sample_id"]
                for item in card["curated"]["positive_pairs"]],
            "mitigation": card["curated"]["mitigation"],
        })
    write_csv(OUT / "fp8_per_image.csv", rows)
    return rows


def regenerate_fp8_csv_only() -> int:
    fp_cards = load_json(OUT / "fp8_analysis.json")
    order = None
    summary_path = ANALYSIS / "summary.json"
    if summary_path.exists():
        order = load_json(summary_path).get("fp8_ids")
    rows = write_fp8_per_image_csv(fp_cards, order=order)
    # Validate one-to-one consistency with the existing JSON cards.
    by_id = {row["sample_id"]: row for row in rows}
    assert set(by_id) == set(fp_cards), (set(by_id) ^ set(fp_cards))
    for sid, card in fp_cards.items():
        row = by_id[sid]
        assert row["final_verdict"] == card["final_verdict"]
        assert row["final_local"] == card["final_local"]
        assert row["C_verdict_local"] == (
            f"{card['arms']['C']['verdict']}/{card['arms']['C']['local']}")
    print(f"regenerated fp8_per_image.csv with {len(rows)} rows")
    return len(rows)


def load_all():
    samples = {x["sample_id"]: x for x in load_json(SAMPLES)["samples"]}
    c = {r["sample_id"]: r for r in load_json(C_RECORDS)}
    b = {r["sample_id"]: r for r in load_json(B_RECORDS)}
    a = {}
    for p in sorted(glob.glob(str(A_RECORDS_GLOB))):
        for r in load_json(Path(p)):
            a[r["sample_id"]] = r
    return samples, a, b, c


def trace_path(rec: dict) -> Path:
    p = Path(rec.get("trace_path") or "")
    if not p.is_absolute():
        p = ROOT / p
    return p


def load_trace(rec: dict) -> dict:
    p = trace_path(rec)
    return load_json(p) if p.exists() else {}


def parse_planning(raw: str) -> Dict[str, str]:
    return AUDIT.parse_planning_fields(raw or "")


def extract_verdict_json(raw: str) -> Optional[dict]:
    m = re.search(r"<verdict\s*>\s*(.*?)\s*</verdict>", raw or "", re.S)
    body = m.group(1).strip() if m else ""
    if not body:
        m2 = re.search(r"<verdict>\s*(\{.*\})", raw or "", re.S)
        body = m2.group(1).strip() if m2 else ""
    if body:
        try:
            obj = json.loads(body)
            if isinstance(obj, dict):
                return obj
        except Exception:
            # try first balanced JSON object
            start = body.find("{")
            if start >= 0:
                depth = 0
                for i, ch in enumerate(body[start:], start):
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            try:
                                return json.loads(body[start:i + 1])
                            except Exception:
                                break
    return None


def extract_finish_text(raw: str) -> str:
    m = re.search(r"<finish_investigation>(.*?)</finish_investigation>",
                  raw or "", re.S)
    return (m.group(1).strip() if m else "")


def extract_calls(raw: str) -> List[dict]:
    out = []
    # Prefer calls after </planning>; if none, scan whole raw text.
    tail = raw.split("</planning>", 1)[1] if "</planning>" in (raw or "") else (raw or "")
    for m in re.finditer(
            r"<call_(probe|trufor|pim)>\s*(?:\[([0-9,\s]+)\])?\s*</call_\1>",
            tail):
        bbox = None
        if m.group(2):
            try:
                vals = [int(x) for x in re.findall(r"\d+", m.group(2))]
                if len(vals) == 4:
                    bbox = vals
            except Exception:
                bbox = None
        out.append({"tool": m.group(1), "bbox": bbox, "raw": m.group(0)})
    if not out:
        for m in re.finditer(
                r"<call_(probe|trufor|pim)>\s*(?:\[([0-9,\s]+)\])?\s*</call_\1>",
                raw or ""):
            bbox = None
            if m.group(2):
                vals = [int(x) for x in re.findall(r"\d+", m.group(2))]
                if len(vals) == 4:
                    bbox = vals
            out.append({"tool": m.group(1), "bbox": bbox, "raw": m.group(0)})
    return out


def bbox_iou(a, b) -> float:
    if not (isinstance(a, list) and isinstance(b, list)
            and len(a) == 4 and len(b) == 4):
        return 0.0
    try:
        ay0, ax0, ay1, ax1 = [float(x) for x in a]
        by0, bx0, by1, bx1 = [float(x) for x in b]
    except Exception:
        return 0.0
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def bbox_contains(outer, inner) -> bool:
    if not (isinstance(outer, list) and isinstance(inner, list)
            and len(outer) == 4 and len(inner) == 4):
        return False
    return (outer[0] <= inner[0] and outer[1] <= inner[1]
            and outer[2] >= inner[2] and outer[3] >= inner[3])


def canon_candidate(c: dict) -> dict:
    """Normalize the candidate_adoption_audit candidate record."""
    ps = c.get("per_source_strength") or {}
    tf = ps.get("trufor") or {}
    pim = ps.get("pim") or {}
    return {
        "candidate_id": c.get("candidate_id"),
        "bbox": c.get("bbox_normalized_1000"),
        "sources": c.get("expert_sources") or c.get("sources") or [],
        "evidence_ids": c.get("evidence_ids") or [],
        "trufor_response": c.get("trufor_region_response"),
        "trufor_reliability": c.get("trufor_region_reliability"),
        "pim_response": c.get("pim_region_response"),
        "mean_response": c.get("overall_mean_response", c.get("mean_response")),
        "reliability": c.get("overall_reliability", c.get("reliability")),
        "is_strong": c.get("is_strong_candidate"),
        "strength_basis": c.get("strength_basis"),
        "trufor_strong": tf.get("strong_candidate"),
        "trufor_basis": tf.get("strength_basis"),
        "pim_strong": pim.get("strong_candidate"),
        "pim_basis": pim.get("strength_basis"),
        "dual_same_region": c.get("two_local_experts_same_region_support"),
        "overlap_bbox": (c.get("overlap") or {}).get("bbox_normalized_1000"),
        "overlap_iou": (c.get("overlap") or {}).get("mask_iou"),
        "overlap_trufor_reliability": (c.get("overlap") or {}).get(
            "trufor_reliability_mean"),
        "merge_iou": c.get("merge_iou"),
        "area_fraction": c.get("area_fraction"),
        "cited_in_final": c.get("cited_in_final_suspicious_regions"),
        "cited_region_bboxes": c.get("cited_region_bboxes"),
        "adopted_as_tampered": c.get("adopted_as_tampered"),
        "outcome_class": c.get("outcome_class"),
        "discussion_segments": c.get("discussion_segments_raw") or [],
        "per_source": c.get("per_source") or {},
    }


def artifact_paths(rec: dict, tr: dict, sample: dict) -> dict:
    ev = {t.get("call_id"): t for t in (tr.get("evidence_chain") or [])
          if t.get("call_id")}
    out = {"original_image": sample.get("path")}
    for tool, tok in ev.items():
        paths = []
        if tok.get("diagnostic_region_image"):
            paths.append(tok["diagnostic_region_image"])
        for v in (tok.get("artifact_layout") or {}).values():
            if isinstance(v, dict) and v.get("path"):
                paths.append(v["path"])
        # PIM anomaly map may exist on disk even when layout is empty.
        eid = tok.get("evidence_id")
        diag = tok.get("diagnostic_region_image") or ""
        if eid and diag:
            ddir = (ROOT / diag).parent
            for name in (f"anomaly_map_{eid}.png", f"confidence_map_{eid}.png"):
                rel = str((ddir / name).relative_to(ROOT)) if ddir.is_relative_to(ROOT) else str(ddir / name)
                if (ROOT / rel).exists() or (ddir / name).exists():
                    if rel not in paths:
                        paths.append(rel)
        out[tool] = {"evidence_id": eid, "paths": paths}
    return out


def trace_turns(rec: dict, tr: dict) -> List[dict]:
    md = tr.get("metadata") or {}
    model_calls = md.get("model_calls") or []
    tr_by_turn = {t.get("turn"): t for t in (rec.get("phase_turn_records") or [])}
    turns = []
    for mc in model_calls:
        turn = mc.get("turn")
        raw = mc.get("raw_output") or ""
        pt = tr_by_turn.get(turn) or {}
        vj = extract_verdict_json(raw)
        planning = parse_planning(raw)
        calls = extract_calls(raw)
        finish = extract_finish_text(raw)
        action_tags = re.findall(r"<(call_\w+|finish_investigation|verdict)>",
                                 raw.split("</planning>", 1)[1]
                                 if "</planning>" in raw else raw)
        reasoning = ""
        m = re.search(r"<reasoning>(.*?)</reasoning>", raw, re.S)
        if m:
            reasoning = m.group(1).strip()
        turns.append({
            "turn": turn,
            "protocol_mode": mc.get("protocol_mode"),
            "attempt": mc.get("attempt"),
            "valid": mc.get("valid"),
            "phase": pt.get("phase"),
            "context": pt.get("context"),
            "action_type": pt.get("action_type"),
            "tool": pt.get("tool"),
            "call_outcome": pt.get("call_outcome"),
            "planning_fields": planning,
            "calls_in_output": calls,
            "action_tags": action_tags,
            "verdict_json": vj,
            "finish_text": finish,
            "reasoning": reasoning,
            "raw_output": raw,
        })
    return turns


def expert_tokens(tr: dict) -> Dict[str, dict]:
    out = {}
    for t in tr.get("evidence_chain") or []:
        cid = t.get("call_id")
        if cid and cid not in out:
            out[cid] = t
    return out


def sample_fp_card(sid: str, rec: dict, tr: dict, sample: dict,
                   arm_records: Dict[str, dict]) -> dict:
    ca = (tr.get("metadata") or {}).get("candidate_adoption_audit") or {}
    cands = [canon_candidate(c) for c in (ca.get("candidates") or [])]
    tokens = expert_tokens(tr)
    turns = trace_turns(rec, tr)
    first_planning = {}
    first_call = None
    for t in turns:
        if t.get("planning_fields"):
            first_planning = t["planning_fields"]
            first_call = t.get("calls_in_output") or []
            first_call_turn = t.get("turn")
            break
    # evidence tokens summary
    expert = {}
    for tool, tok in tokens.items():
        expert[tool] = {
            "evidence_id": tok.get("evidence_id"),
            "raw_metric": tok.get("raw_metric"),
            "strength": tok.get("strength"),
            "map_stats": tok.get("map_stats"),
            "phenomenon": tok.get("phenomenon"),
            "support": tok.get("support"),
            "candidate_regions_token": tok.get("candidate_regions") or [],
            "pim_region_check": tok.get("pim_region_check"),
            "artifact_paths": artifact_paths(rec, tr, sample).get(tool),
        }
    pim_rc = rec.get("pim_region_check") or next(
        (t.get("pim_region_check") for t in tokens.values()
         if t.get("pim_region_check")), None)
    final_regions = rec.get("suspicious_regions") or []
    final_bbox = (final_regions[0].get("bbox") if final_regions else None)
    # candidate alignment to final bbox
    for c in cands:
        c["iou_with_final_bbox"] = bbox_iou(c.get("bbox"), final_bbox)
    formal_history = []
    for s in (rec.get("investigation_snapshots") or []):
        if s.get("node") == "formal_verdict":
            formal_history.append({
                "turn": s.get("model_turn"),
                "verdict": s.get("candidate_verdict"),
                "local": s.get("candidate_local_manipulation"),
                "global_status": (s.get("global_investigation") or {}).get("status"),
                "local_status": (s.get("local_investigation") or {}).get("status"),
            })
    # first turn whose model output formal verdict JSON has local Tampered
    adoption_turn = None
    adoption_quote = ""
    for t in turns:
        vj = t.get("verdict_json")
        if vj and str(vj.get("local_manipulation") or "").lower() == "tampered":
            adoption_turn = t.get("turn")
            adoption_quote = (t.get("reasoning") or t.get("raw_output") or "")[:1500]
            break
    # first finish that already declares local tampering / or formal adoption
    finish_quotes = []
    for t in turns:
        if t.get("finish_text"):
            finish_quotes.append({"turn": t.get("turn"), "text": t["finish_text"][:1200]})
    arms = {}
    for arm in "ABC":
        r = arm_records[arm].get(sid, {})
        arms[arm] = {
            "verdict": r.get("verdict"),
            "local": r.get("local_manipulation"),
            "order": r.get("executed_order"),
            "regions": [x.get("bbox") for x in (r.get("suspicious_regions") or [])],
            "reasoning_excerpt": (r.get("reasoning") or "")[:700],
            "verdict_validation_failed": r.get("verdict_validation_failed"),
            "expert_calls": r.get("expert_calls"),
        }
    return {
        "sample_id": sid,
        "dataset": sample.get("dataset"),
        "group": sample.get("group"),
        "label": sample.get("label"),
        "local_truth": sample.get("local_manipulation"),
        "image_path": sample.get("path"),
        "image_size": (tr.get("metadata") or {}).get("image_size"),
        "first_planning": first_planning,
        "first_call_in_output": first_call,
        "first_call_turn": first_call_turn,
        "order": rec.get("executed_order"),
        "first_tool": rec.get("first_tool"),
        "expert_calls": rec.get("expert_calls"),
        "model_turns": rec.get("model_turns"),
        "probe_score": rec.get("probe_score"),
        "trufor_score": rec.get("trufor_score"),
        "artifacts": artifact_paths(rec, tr, sample),
        "expert": expert,
        "pim_region_check": pim_rc,
        "candidates": cands,
        "final_verdict": rec.get("verdict"),
        "final_local": rec.get("local_manipulation"),
        "final_regions": final_regions,
        "final_bbox": final_bbox,
        "formal_history": formal_history,
        "adoption_turn": adoption_turn,
        "adoption_quote": adoption_quote,
        "finish_quotes": finish_quotes,
        "final_reasoning": rec.get("reasoning"),
        "final_report": rec.get("report"),
        "synthesis": rec.get("synthesis"),
        "last_check_checks": rec.get("last_check_checks"),
        "verdict_validation": rec.get("verdict_validation"),
        "arms": arms,
        "turns": turns,
    }

# ---------------------------------------------------------------------------
# Offline analyst notes (grounded in original images, heatmaps, reliability
# maps, candidate packs and full MLLM conversations; no runtime changes).
# ---------------------------------------------------------------------------
FP_CURATED = {
    "genimage__SD15__836_sdv5_00039__q95": {
        "visual_scene": "512×512 灰背景/粗糙地面上的红色框太阳镜（SD1.5 生成图，PROBE 0.99997）。镜腿、镜框上缘有明显高光/细条状结构；无局部编辑真值。",
        "candidate_content": "仅调用 TruFor（未调用 PIM）。TruFor 图级 0.1116；c1 bbox [219,486,301,713]（y219-301,x486-713，镜框上缘/镜腿连接处）响应0.776、可靠性0.650；c2 [213,717,250,787] 0.757/0.799；c3 [248,822,258,842] 0.509/0.610。异常图热区集中在镜框上缘和镜片轮廓，可靠性图在镜框/镜片大面积高值。",
        "same_region_verdict": "PIM 未测量，不能声称双专家同区；模型仅用 TruFor 强候选 c1，最终区域与 c1 完全一致。",
        "model_issue": "模型读到强候选门槛刚好满足（响应0.776≥0.75且可靠性0.650≥0.60），在无可见编辑痕迹下按 §14.151 深判规则“强 TruFor+高可靠性+无具体同区反证可独立支持 Tampered”直接采纳；PIM 仍可调用但以“无明确局部疑点”跳过。不是数值误读，也不是跨区融合；是把 AI 生成物体边缘/镜框高光引起的专家高响应当成局部编辑，规则对近阈值强候选缺少额外核验。",
        "response_source": "专家自身误报+生成图像对象边界/高光伪影；无真实局部编辑。",
        "evidence_support": "现有证据不足以支持真实局部编辑：原图镜框/镜腿为完整物体结构，无替换/拼接/缺失痕迹；TruFor c1 低于高响应档上限，两项指标仅在阈值附近；无 PIM 同区确认。",
        "ab_summary": "A 也误报（Fake/Tampered，probe→trufor→pim，PIM在c1均值0.033不支持仍采纳 c1）；B 判 Fake/Uncertain（非FP，PIM在c1无高响应后对强 TruFor 持不确定）；C 判 Fake/Tampered 且跳过 PIM。说明 A 已有同类误差，B 曾以 PIM 非确认保持保守，C 的“强 TruFor 可独立支持”规则把近阈值强候选重新推向 FP。",
        "positive_pairs": [
            {"sample_id": "columbia__canong3_kodakdcs330_sub_04__edited", "why": "同一“单 TruFor 强候选无需 PIM”路径的正例：TruFor 0.989/0.923，远高于阈值，原图有清晰圆形拼接/遮挡异常，最终正确 Tampered。"},
            {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "why": "单 TruFor 0.993/0.988 强候选正例；真正局部编辑对象与高响应 bbox 完全重合。"},
            {"sample_id": "autosplice__44747__edited", "why": "强 TruFor 0.903/0.814 + PIM 同区0.918（IoU 0.898）双强正例，说明高响应/可靠性+同区证据的强度分布。"},
        ],
        "mitigation": "对仅由 TruFor 单专家、且响应/可靠性接近强档下界的候选，要求更强间隔（更高响应/可靠性）或 PIM 同区复核/可见内容矛盾；不要因“无可见痕迹”自动把近阈值强候选升级为 Tampered。",
    },
    "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95": {
        "visual_scene": "500×333 真实照片：石砌外墙前黑色金属围栏，左下白色休闲椅，右上亮黄色框架椅（画面构图/物体摆放不寻常但无局部编辑真值）。",
        "candidate_content": "首调 PIM，bbox [580,130,900,550]（y580-900,x130-550，实际为左下白色休闲椅区域，不是模型所称黄色椅子区域）。PIM 在请求区域 mean≈0.0019/peak≈0.094/高响应0像素；PIM 独立 c1 [141,634,628,892]（y141-628,x634-892，右上黄色椅子）均值0.817（未达0.90强档）。随后 TruFor 同请求 bbox：c4 [964,334,1000,394] 0.615/可靠性0.743；c5 [315,512,366,536] 0.530/0.814；均未达强档。",
        "same_region_verdict": "两位专家均未在最终 bbox [580,130,900,550] 内给出高响应；PIM c1 在另一实际区域（右上黄椅），TruFor c4/c5 也不同区；模型明确写“不重合/无法形成同区共同支持”，却仍把 PIM c1 与请求区域“内容上相关”作为局部支持。",
        "model_issue": "分类：模型空间坐标/视觉理解错误+跨区错误融合+非强证据升级。首轮把 bbox 标成“黄色椅子区域”但坐标落在左下白椅；PIM 实际高响应恰在黄椅却因请求区域写错被判为区外；最终 bbox 仍用错误请求区域 [580,...]（白椅）。模型把真实照片的物体摆放/透视不寻常误读为“悬浮/无支撑/边缘融合异常”，在两个工具均未支持最终区域、无强候选的情况下采纳 Tampered（不是专家高响应支持，而是以视觉叙述替代专家证据）。",
        "response_source": "模型视觉误读/坐标错配（真实照片自然场景被当作编辑）；PIM 对黄色椅子/显著物体的高响应为专家误报（非编辑）；TruFor 弱响应属噪声。",
        "evidence_support": "现有证据不支持：两专家实际高响应区域与最终区域不重合，请求区域 PIM 为零响应；无任何同区高响应或强候选。",
        "ab_summary": "A（probe→trufor，无PIM）看到 TruFor c4/c5 非强+石墙/栏杆自然，判 Real/Not tampered；B（probe→trufor→pim）识别 PIM 高响应在黄色椅子且与 TruFor 区域无关，判 Real/Not tampered；C 首调 PIM 且未调 PROBE，凭错误坐标与“悬浮椅子”视觉叙述判 Fake/Tampered。C 为新增 FP，根因是 §14.150 局部优先/允许 PIM 独立候选更新 bbox 的提示在无校准视觉证据下被误用。",
        "positive_pairs": [
            {"sample_id": "autosplice__44747__edited", "why": "双强同区正例：TruFor 0.903/0.814、PIM 0.918、IoU 0.898，最终 bbox 与两专家高响应同区。"},
            {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "why": "双强同区正例 IoU 0.973，最终区域即专家高响应区域（真实添加叶片）。"},
        ],
        "mitigation": "工程/提示共同约束：最终 Tampered 区域必须与至少一个专家高响应候选/请求区域实际重叠（不能只靠 evidence_id 回填），区外高响应不得转写为请求区域支持；非强候选且两工具均不支持最终区域时只能 Uncertain/Not tampered，除非有具体可见内容编辑正证。SFT 训练空间坐标与区域一致性、避免把自然摆拍当编辑。",
    },
    "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95": {
        "visual_scene": "500×333 真实照片：蓝色海水中一条鲸鲨（自然斑点纹理与轮廓；无局部编辑真值）。",
        "candidate_content": "顺序 probe→trufor→pim。TruFor c1 [372,108,847,764]（y372-847,x108-764，鲸鲨主体）响应0.840、可靠性0.474（未达0.60强档）；PIM 同区合并 c1 响应0.853（未达0.90强档），mask IoU 0.722（交叠 bbox [432,110,832,574]）；两专家均非强。异常图/可靠性图热区覆盖鲸鲨身体与轮廓。",
        "same_region_verdict": "两位专家真正同区（合并候选 c1，IoU 0.722）；模型没有混用不同区域，但该双专家同区仍是两个非强候选。",
        "model_issue": "分类：模型误用“同区有效响应可相互加强（不要求最高分档）”规则，把两个非强响应（TruFor 可靠性0.474、PIM 0.853）在无任何可见编辑痕迹/自然斑点背景上合并升级为 Tampered；模型自己在最终理由承认“虽未达强档”，却以“无具体同区反证”补足强度。属于知道证据弱仍过度采纳，且违反‘没有找到自然结构解释不能把弱证据升级为强证据’的谨慎原则（深判 CN_DEEP 文本反而写了同区有效可加强/不要求最高分档，见代码归属）。",
        "response_source": "专家对自然显著物体（鲸鲨整体/斑点纹理）的自身误报，非真实局部编辑；无生成伪影（真实照片）。",
        "evidence_support": "不足以支持编辑：两专家响应均在阈值下方且 TruFor 可靠性明显偏低；原图鲸鲨为整体自然对象，无局部拼接/替换/缺失。",
        "ab_summary": "A（probe→trufor，无PIM）指出 TruFor 0.840/可靠性0.474非强且自然斑点，判 Real/Not tampered；B（probe→trufor→pim）虽也识别双专家同区，但强调自然鲸鲨纹理无可见编辑，判 Real/Not tampered；C 在 LAST CHECK 返回后调完两专家，把非强同区升级为 Tampered。C 为新增 FP；根因是 §14.151 深判证据融合提示允许非强同区互证 + 模型过度采纳。",
        "positive_pairs": [
            {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "why": "双强同区正例：TruFor 0.988/0.981、PIM 0.964，IoU 0.973，远高于强档。"},
            {"sample_id": "autosplice__41587__edited", "why": "双强同区正例：TruFor 0.877/0.777、PIM 0.849，IoU 0.622，至少 TruFor 强档满足且存在真实编辑。"},
            {"sample_id": "eb_gen_016_letter_style_real__edited", "why": "非强同区真编辑正例（eb_gen_016_letter_style_real__edited c2：TruFor 0.786/0.432、PIM 0.810、IoU 0.884，真实黄色花朵插入）；说明单靠‘非强双专家一律拒绝’会损失这类真实编辑，需要语义/内容校准，而非只抬阈值。"},
        ],
        "mitigation": "提示中明确：双专家同区仅提升可信度的正向支持，不能把两者均非强且无可核实内容证据的候选自动升级；至少要求 TruFor 强档或 PIM 强档，或提供具体可见内容异常/水印排除核对；更根本需要 SFT/专家校准区分自然主体高响应与真实局部编辑。",
    },
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95": {
        "visual_scene": "2304×1792 Firefly 生成的多人热气球自拍（PROBE 0.7106）；前景左下大手臂/手与人物面部，局部无编辑真值。",
        "candidate_content": "顺序 probe→trufor→pim。TruFor c1/c2/c3 位于人物面部区域，最高 c1 [235,455,388,611]（y235-388,x455-611）响应0.708、可靠性0.396（非强），c2/c3 类似；PIM 请求核对 c1 区域 mean 0.0129/peak0.035/高响应0（不同区），但 PIM 独立 c4 [767,74,1000,318]（y767-1000,x74-318，左下前景手臂/皮肤）响应0.925（PIM强档≥0.90）。PIM 热图红区在手臂/前景大块皮肤。",
        "same_region_verdict": "不真正同区：TruFor 三个候选在面部，PIM c4 在前景手臂；请求区域 PIM 无响应；模型明确写“c4为独立候选，不与TruFor同区，不能写成同区共同支持”，没有混用同区，但把独立 PIM 强响应当作充分证据。",
        "model_issue": "分类：PIM 独立强响应被过度采纳+模型忽略内容/语义（AI 生成自拍中前景手臂/皮肤是正常主体而非局部改写）；模型知道 PIM 无可靠性图且不与 TruFor 同区，仍以“无具体同区反证”支持 Tampered。知道其他解释（手臂自然）在 B 中曾正确否决，C 却未执行。",
        "response_source": "PIM 专家对生成图像前景大面积皮肤/手臂的自身误报/生成伪影；非真实编辑。",
        "evidence_support": "不足以支持编辑：手臂/人物为完整自然生成主体，TruFor 面部候选非强且不与其重叠；PIM 无可靠性图，单凭均值0.925无法区分生成伪影与编辑。",
        "ab_summary": "A（probe→trufor，无PIM）TruFor 面部非强→判 Not tampered；B（probe→trufor→pim）召回了 PIM 独立 c4 0.925，但明确该区域为手臂/吊篮边缘、原图自然无编辑，判 Not tampered；C 采纳 PIM c4 独立强响应判 Tampered。C 为新增 FP，直接由 §14.151/§14.150 提示“PIM 独立强响应证据充分时可独立支持 Tampered/可更新 bbox”触发，模型用其替代了 B 的内容合理性审查。",
        "positive_pairs": [
            {"sample_id": "autosplice__63067__edited", "why": "同类“PIM 单专家强候选”正例：PIM c4 0.941 覆盖真实编辑对象（头盔区域），最终正确 Tampered；仅有 PIM 高响应并不能区分两者，需结合原图对象/编辑语义。"},
            {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "why": "双强同区正例（TruFor 0.988/0.981+PIM 0.964），PIM 不是孤立强响应。"},
        ],
        "mitigation": "提示/PIM 证据投递中要求 PIM 单专家强候选必须同时给出具体内容级编辑证据（不是外观自然/无痕迹反证），并在 AI 生成图（高 PROBE Fake）上对皮肤、人体、大面积前景等常见生成伪影提高怀疑/优先 Uncertain；SFT 正反例覆盖 PIM-only 强但区域为正常主体 vs 真实替换对象。",
    },
    "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95": {
        "visual_scene": "2048×2048 Seedream 生成的燕尾服男性半身像（PROBE 0.995）；面部、领结、西装边缘为生成主体，无局部编辑真值。",
        "candidate_content": "顺序 probe→trufor→pim。TruFor 自有 c1 [269,465,584,766]（y269-584,x465-766，面部/上身/服装，注：合并后候选 bbox 为 [133,455,584,766]）响应0.719、可靠性0.337（非强）；其余 TruFor c2/c3 响应0.749/0.352、0.637/0.357（非强）。PIM 热图整张脸/头部大红，独立高响应 bbox [133,455,961,841]，在合并 c1 区域响应0.955（PIM强档≥0.90）；两热区 IoU 仅0.412（交叠 bbox [269,465,481,667]）。",
        "same_region_verdict": "部分重叠并合并为 c1（IoU 0.412）；模型称“同区响应”并引用重叠，但空间重叠仅弱/部分，且 TruFor 可靠性低。模型没有把完全无关区域硬说成同区，但把弱重叠当强同区互证。",
        "model_issue": "分类：PIM 强响应+弱同区重叠+低 TruFor 可靠性被过度融合；生成人脸/服装的专家误报被当作编辑。模型明确知道 TruFor 可靠性偏低、PIM 无可靠性图，仍以 PIM 0.955 + 弱重叠 + 无同区反证支持 Tampered。",
        "response_source": "专家对 AI 生成人脸/头部/西装边缘的自身误报/生成伪影；非局部编辑。",
        "evidence_support": "不足以支持编辑：最终区域为生成人物完整头部/上身，TruFor 可靠性0.337低且重叠IoU0.412；PIM 强响应在生成人脸常见高响应区。",
        "ab_summary": "A（probe→trufor，无PIM）认为 TruFor 三个候选均非强且位于服装/背景，判 Fake/Not tampered；B（probe→trufor→pim）与 C 同样被 PIM 0.955+IoU0.412 说服判 Fake/Tampered（B 已 FP）；C 延续同类错误，属 B 遗留而非 C 新增；A 因未调 PIM 避开。",
        "positive_pairs": [
            {"sample_id": "autosplice__41587__edited", "why": "正例双强同区：TruFor 0.877/0.777（满足强档）与 PIM 0.849，IoU 0.622，真实黄色出租车区域插入。"},
            {"sample_id": "autosplice__44747__edited", "why": "双强同区正例 IoU 0.898、TruFor 可靠性0.814；与 dfe5 的低可靠性0.337/低IoU0.412形成对照。"},
        ],
        "mitigation": "融合规则需区分“有重叠”与“同区强支持”：TruFor 可靠性<0.60时，PIM 强响应加低 IoU 不应自动升级；要求更高重叠/更强 TruFor 或具体内容变化；PIM 对生成人脸的强响应需要校准/抑制。",
    },
    "eb_gen_081_ostrich__original": {
        "visual_scene": "1024×1024 EditBench 生成原图：卡通草原/球场有鸵鸟、多只狗、球门、帐篷；右下角清晰可见“Parti ImagenSR”生成器水印（无局部编辑真值）。",
        "candidate_content": "顺序 probe→trufor→pim。TruFor c1 [914,866,991,987]（y914-991,x866-991，右下角水印区域）响应0.873、可靠性0.805（强档）；TruFor 异常图热区压在右下角水印框上，可靠性高。PIM 请求同 bbox，请求区域 mean0.808/peak0.992/高响应占比0.847，合并 c1 PIM 均值0.902（候选级 PIM 强档刚过0.90），IoU0.834；PIM 热图同一右下角水印高响应，另有其他小候选 c3/c4。",
        "same_region_verdict": "两专家确实同区（IoU0.834，均指向右下角水印区域），不是跨区混用；但该同区正是可见水印。",
        "model_issue": "分类：忽略已知/可见水印（知道合理解释仍过度采纳）+以强同区规则覆盖非内容结构排除。模型在调用 PIM 的 planning 中已写“右下角有‘Parti ImagenSR’水印”，仍称该区域为待确认局部编辑；最终写“无具体同区反证”，把水印区域强候选采纳为 Tampered。PIM 0.902/0.808 也与 TruFor 0.873/0.805 一致指向水印，但两者都是对水印结构的响应。",
        "response_source": "专家对生成器水印的高响应（水印为非目标结构）+模型未执行水印排除规则；非真实局部编辑。",
        "evidence_support": "现有证据明确支持水印解释：c1 bbox 与图像右下角“Parti ImagenSR”水印位置/形状完全吻合，模型初始视觉也识别水印；水印属于 EditBench 原始生成图自带标识，不是局部内容编辑。",
        "ab_summary": "A（probe→trufor，无PIM）同样把 c1 强 TruFor 当 Tampered（FP）；B（probe→trufor→pim）明确识别右下角为“Parti ImagenSR”水印并排除 c1，判 Fake/Not tampered；C 因 §14.151 强同区规则忽略水印，判 Fake/Tampered（A/C FP，B 正确）。C 相对 B 回归。",
        "positive_pairs": [
            {"sample_id": "eb_gen_081_ostrich__edited", "why": "同一 EditBench 样本编辑版正例：同一张图右下角水印仍在，真正编辑是中央添加的大鸵鸟；C 正确排除水印强候选 c2，采纳中央弱/双专家 c1 并判 Tampered（正确）。说明水印排除规则可行且不会毁掉真实编辑检测。"},
        ],
        "mitigation": "在候选审计/提示中强制：若最终强候选 bbox 与可见水印/logo（尤其模型自己已识别的水印文本）位置吻合且文本/形状可解释热区，则必须排除该候选并禁止以其支撑 Tampered；工程上可对已知生成器水印区域做离线检查或要求模型逐项写排除依据。",
    },
    "eb_gen_026_bird__original": {
        "visual_scene": "1024×1024 EditBench 生成原图：水下珊瑚礁与一条形态异常的黄色鸟形生物；右下角清晰可见“Imagen”水印（无局部编辑真值）。",
        "candidate_content": "顺序 trufor→pim→probe。TruFor c2 [945,854,1000,991]（y945-1000,x854-991，右下角 Imagen 水印）响应0.889、可靠性0.656（强档）；TruFor 异常图另在底部珊瑚/中央鸟形有响应；候选 c1 [731,114,983,593] 0.681/0.415 非强。PIM 请求中央鸟形框 [280,150,600,580] 响应 mean0.122/peak0.855/高响应占比0.069，same_region_support=false；独立 c4 [429,306,575,475] 0.677；但 PIM 热图在右下角水印也形成合并候选 c2，PIM 均值0.818（非强），与 TruFor c2 IoU0.851。最终模型采纳 c2 水印区域，bbox [945,854,1000,991]。",
        "same_region_verdict": "两专家在同区（右下角水印 c2，IoU0.851），但 TruFor 强、PIM 非强；模型也提到中央 c1/c4 不同区并明确不构成同区。没有跨区混合，但把水印同区当真编辑。",
        "model_issue": "分类：模型漏识可见水印并在最终文本明确否认“该区域无可见自然结构（如水印、文字、边缘）可解释异常”；同时首调 TruFor、无 PROBE 即先做局部，未先视觉核对右下角。TruFor 强档 c2 压过水印解释，PIM c2 合并进一步强化。知道生成器水印却未识别（视觉错误/幻觉）。",
        "response_source": "TruFor/PIM 对 Imagen 水印的强响应（专家对非目标结构误报）+模型视觉漏识/否认水印；非真实编辑。",
        "evidence_support": "现有图像明确显示右下角“Imagen”水印，位置/形状/覆盖与 c2 热区一致；原图是 AI 生成的整图（PROBE 0.9805 Fake）但无局部编辑真值。水印应排除 c2。",
        "ab_summary": "A（probe→trufor→pim）明确识别 c2 为“Imagen”水印并排除，判 Fake/Not tampered；B（probe→trufor→pim）也识别水印但认为位置形状不完全吻合，保守判 Fake/Uncertain（未误报 Tampered）；C 首调 TruFor/PIM、最终直接否认水印判 Fake/Tampered。C 为新增 FP；根因是模型视觉未核对水印+强候选采纳，A/B 曾避免。",
        "positive_pairs": [
            {"sample_id": "eb_gen_026_bird__edited", "why": "编辑版正例：同一水印仍在，真实编辑是黄色鸟体被大幅复制/重绘；C 正确排除水印强候选 c2，采纳鸟体区域并判 Tampered。说明应排除水印候选而非放弃其他真实编辑区域。"},
        ],
        "mitigation": "提示/证据投递要求：任何强候选在采纳前必须核对原图画面内容；若候选位于图像角落且存在可见“Imagen/Parti”等生成器水印/Logo，直接标为可解释并排除；禁止用“无可见水印”空泛否认覆盖实际可见文字。可加入离线水印/文字 OCR 检测辅助或 SFT 视觉对齐样本。",
    },
    "eb_gen_016_letter_style_real__original": {
        "visual_scene": "1024×1024 EditBench 生成原图：红砖墙嵌白色立体字母（MONKEY BANANAS 片段）与一朵黄花；右下角有“Imagen”水印（无局部编辑真值）。",
        "candidate_content": "顺序 probe→trufor→pim。TruFor c1 [946,854,1000,991]（y946-1000,x854-991，右下角 Imagen 水印）响应0.896、可靠性0.655（强档）；另有字母/砖缝弱候选。PIM 请求同 c1 区域，mean0.400/peak0.855/高响应占比0.409，same_region=true（合并 c1，IoU0.509）；PIM 独立 c4 [710,558,845,1000] 0.766、c5 [540,409,649,498] 0.629。最终模型采纳 c1 水印区域为 Tampered。",
        "same_region_verdict": "两专家在 c1 有重叠（IoU0.509，PIM同区mean0.400仅中等、非强），但该重叠区域仍是 Imagen 水印；模型以“PIM 高响应（peak 0.855/高响应占比0.409）”暗示支持，忽略 PIM 区域均值仅0.400不够强。",
        "model_issue": "分类：将整图生成标识水印误认为后期局部编辑+过度解读PIM峰值/高响应占比为强支持。模型在最终文本直接写“右下角‘Imagen’水印疑似AI生成标识…可能为后期添加”并据此判 Tampered，把 AI 生成图像自带水印/文字当成局部内容编辑；PIM 均值0.400（中等）被描述为支持，TruFor强档0.896/0.655也落在水印上。",
        "response_source": "专家对可见 Imagen 水印的强/中响应+模型把生成器水印当作本地添加/编辑的语义误判；非真实局部编辑。",
        "evidence_support": "原图显示 Imagen 水印为生成图自带标识，位置/形状与 c1 完全吻合；无其他内容编辑证据。EditBench original 真值为 Not tampered；证据不足以支持局部编辑。",
        "ab_summary": "A（probe→trufor，无PIM）识别水印边缘并排除低响应候选，判 Real/Not tampered（局部正确，总体Real与GT Fake不符但非本FP）；B（probe→trufor→pim）同样把 Imagen 水印当编辑判 Uncertain/Tampered，且 validation_failed（local_tampered_overall_not_fake预算耗尽/synthesis跳过，FP）；C 判 Fake/Tampered（FP）。B/C 持续错误，A 正确避免；属跨版本遗留问题，根因是水印语义与“水印=后期添加”误解。",
        "positive_pairs": [
            {"sample_id": "eb_gen_016_letter_style_real__edited", "why": "编辑版正例：真实编辑是字母间插入黄色花朵，PIM 热图集中在黄花（mean≈0.810 与 TruFor c2 0.786/0.432 双专家非强同区），水印位置仍存在但未被采纳；C 正确判 Tampered。说明水印应排除，真实内容变化才是编辑证据。"},
        ],
        "mitigation": "明确区分“AI 生成器水印/标识”和“局部内容编辑”：可见水印/logo 属于非目标结构，不能用其响应或‘可能后期添加’支持 Tampered；对 PIM 只引用区域均值/强档判定，不引用 peak/高比例冒充强支持。SFT 正反例明确水印场景与真实花朵插入场景。",
    },
}

POSITIVE_SAMPLES = [
    "autosplice__44747__edited",
    "autosplice__41587__edited",
    "autosplice__63067__edited",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "columbia__canonxt_kodakdcs330_sub_11__edited",
    "columbia__canong3_kodakdcs330_sub_04__edited",
    "eb_gen_081_ostrich__edited",
    "eb_gen_026_bird__edited",
    "eb_gen_016_letter_style_real__edited",
]


def positive_summary(sid: str, rec: dict, tr: dict, sample: dict) -> dict:
    ca = (tr.get("metadata") or {}).get("candidate_adoption_audit") or {}
    cands = [canon_candidate(c) for c in (ca.get("candidates") or [])]
    final_regions = rec.get("suspicious_regions") or []
    fbbox = final_regions[0].get("bbox") if final_regions else None
    for c in cands:
        c["iou_with_final_bbox"] = bbox_iou(c.get("bbox"), fbbox)
    best = max(cands, key=lambda c: c.get("iou_with_final_bbox") or 0.0) if cands else None
    strong = [c for c in cands if c.get("is_strong")]
    dual = [c for c in cands if c.get("dual_same_region")]
    return {
        "sample_id": sid,
        "dataset": sample.get("dataset"),
        "group": sample.get("group"),
        "label": sample.get("label"),
        "local_truth": sample.get("local_manipulation"),
        "final_verdict": rec.get("verdict"),
        "final_local": rec.get("local_manipulation"),
        "order": rec.get("executed_order"),
        "final_bbox": fbbox,
        "final_regions": final_regions,
        "best_candidate": best,
        "strong_candidates": strong,
        "dual_candidates": dual,
        "candidates": cands,
        "reasoning_excerpt": (rec.get("reasoning") or "")[:900],
        "artifacts": artifact_paths(rec, tr, sample),
    }


def outc(pred: Optional[str], truth: Optional[str]) -> str:
    if pred == truth:
        return "correct"
    if pred == "Uncertain":
        return "abstain"
    return "wrong"


def correctness_delta(first: str, final: str) -> str:
    if first == final:
        return "unchanged"
    if first != "correct" and final == "correct":
        return "improved"
    if first == "correct" and final != "correct":
        return "worsened"
    return "changed_noncorrect"


def build_stop60(samples: dict, records: dict) -> dict:
    rows = []
    for sid, rec in records.items():
        s = samples[sid]
        trs = rec.get("phase_turn_records") or []
        expert_turns = [t for t in trs if t.get("action_type") == "expert_call"]
        effective_calls = [t for t in expert_turns
                           if t.get("call_outcome", "measured") != "duplicate_skipped"]
        finishes = [t for t in trs if t.get("action_type") == "finish_investigation"]
        formal = [t for t in trs if t.get("action_type") == "formal_verdict"]
        first_fin_turn = finishes[0].get("turn") if finishes else None
        first_fv_turn = formal[0].get("turn") if formal else None
        pre_fin = [t for t in effective_calls
                   if first_fin_turn is not None and t.get("turn") is not None
                   and int(t["turn"]) < int(first_fin_turn)]
        pre_fv = [t for t in effective_calls
                  if first_fv_turn is not None and t.get("turn") is not None
                  and int(t["turn"]) < int(first_fv_turn)]
        fin0 = (rec.get("finish_investigation") or [{}])[0]
        f_status = fin0.get("global_status")
        l_status = fin0.get("local_status")
        unmeasured = []
        if f_status != "Measured":
            unmeasured.append("global")
        if l_status != "Measured":
            unmeasured.append("local")
        snaps = [x for x in (rec.get("investigation_snapshots") or [])
                 if x.get("node") == "formal_verdict"]
        fv0 = snaps[0] if snaps else {}
        first_overall = fv0.get("candidate_verdict")
        first_local = fv0.get("candidate_local_manipulation")
        first_g_status = (fv0.get("global_investigation") or {}).get("status")
        first_l_status = (fv0.get("local_investigation") or {}).get("status")
        pre_tools = [t.get("tool") for t in pre_fin]
        pre_fv_tools = [t.get("tool") for t in pre_fv]
        ret_turns = [t.get("turn") for t in (rec.get("phase_transitions") or [])
                     if t.get("kind") == "last_check_return_to_investigation"]
        first_ret = min(x for x in ret_turns if x is not None) if ret_turns else None
        post_calls = [t for t in effective_calls
                      if first_ret is not None and t.get("turn") is not None
                      and int(t["turn"]) > int(first_ret)]
        final_overall = rec.get("verdict")
        final_local = rec.get("local_manipulation")
        first_o_out = outc(first_overall, s["label"])
        first_l_out = outc(first_local, s["local_manipulation"])
        final_o_out = outc(final_overall, s["label"])
        final_l_out = outc(final_local, s["local_manipulation"])
        rows.append({
            "sample_id": sid,
            "dataset": s.get("dataset"),
            "group": s.get("group"),
            "gt_overall": s.get("label"),
            "gt_local": s.get("local_manipulation"),
            "edited": s.get("local_manipulation") == "Tampered",
            "first_tool": rec.get("first_tool"),
            "executed_order": rec.get("executed_order"),
            "expert_calls": rec.get("expert_calls"),
            "model_turns": rec.get("model_turns"),
            "first_finish_turn": first_fin_turn,
            "first_finish_pre_call_count": len(pre_fin),
            "first_finish_pre_tools": pre_tools,
            "first_finish_immediate_after_one_call": len(pre_fin) == 1,
            "first_finish_global_status": f_status,
            "first_finish_local_status": l_status,
            "first_finish_unmeasured_targets": unmeasured,
            "first_finish_unmeasured_count": len(unmeasured),
            "first_finish_reason_excerpt": (fin0.get("reason") or "")[:500],
            "first_formal_turn": first_fv_turn,
            "first_formal_overall": first_overall,
            "first_formal_local": first_local,
            "first_formal_global_status": first_g_status,
            "first_formal_local_status": first_l_status,
            "first_formal_pre_call_count": len(pre_fv),
            "first_formal_pre_tools": pre_fv_tools,
            "first_formal_definite_overall_without_global": bool(
                first_overall in ("Real", "Fake") and first_g_status != "Measured"),
            "first_formal_definite_local_without_local": bool(
                first_local in ("Tampered", "Not tampered")
                and first_l_status != "Measured"),
            "last_check_returns_count": int(
                rec.get("phase_last_check_returns_to_investigation") or 0),
            "last_check_rewrite_only_count": int(
                rec.get("phase_last_check_rewrite_only") or 0),
            "first_last_check_return_turn": first_ret,
            "post_lc_retest_calls": len(post_calls),
            "post_lc_retest_tools": [t.get("tool") for t in post_calls],
            "post_lc_retest_record_field": int(
                rec.get("phase_post_last_check_retests") or 0),
            "final_overall": final_overall,
            "final_local": final_local,
            "first_overall_outcome": first_o_out,
            "first_local_outcome": first_l_out,
            "final_overall_outcome": final_o_out,
            "final_local_outcome": final_l_out,
            "overall_delta": correctness_delta(first_o_out, final_o_out),
            "local_delta": correctness_delta(first_l_out, final_l_out),
            "both_delta": correctness_delta(
                "correct" if (first_o_out == "correct" and first_l_out == "correct")
                else "not_correct",
                "correct" if (final_o_out == "correct" and final_l_out == "correct")
                else "not_correct"),
            "first_overall_correct": first_o_out == "correct",
            "first_local_correct": first_l_out == "correct",
            "final_overall_correct": final_o_out == "correct",
            "final_local_correct": final_l_out == "correct",
            "verdict_validation_failed": rec.get("verdict_validation_failed"),
            "synthesis_status": rec.get("synthesis_status"),
            "last_check_unresolved": rec.get("last_check_unresolved"),
            "coverage_check_status": (rec.get("coverage_check") or {}).get("status"),
            "last_check_checks": [
                {"turn": c.get("turn"), "kind": c.get("kind"),
                 "issues": c.get("issues"), "after_check": c.get("after_check"),
                 "allows_retest": c.get("allows_retest"),
                 "retest_permission_reason": c.get("retest_permission_reason")}
                for c in (rec.get("last_check_checks") or [])],
            "phase_transitions": rec.get("phase_transitions"),
        })
    # aggregates
    n = len(rows)
    by_first = Counter(r["first_tool"] for r in rows)
    immediate = [r for r in rows if r["first_finish_immediate_after_one_call"]]
    immediate_by_first = Counter(r["first_finish_pre_tools"][0] for r in immediate)
    immediate_probe = [r for r in immediate if r["first_finish_pre_tools"] == ["probe"]]
    probe_only_later = [r for r in immediate_probe
                        if any(x in (r["executed_order"] or []) for x in ("trufor", "pim"))]
    probe_only_never = [r for r in immediate_probe
                        if not any(x in (r["executed_order"] or []) for x in ("trufor", "pim"))]
    first_finish_status = Counter(
        (r["first_finish_global_status"], r["first_finish_local_status"]) for r in rows)
    unmeasured_targets = Counter(
        "+".join(r["first_finish_unmeasured_targets"]) or "none" for r in rows)
    pre_fv_dist = Counter(r["first_formal_pre_call_count"] for r in rows)
    pre_fv_ge2 = [r for r in rows if r["first_formal_pre_call_count"] >= 2]
    pre_fv_3 = [r for r in rows if r["first_formal_pre_call_count"] >= 3]
    retest_rows = [r for r in rows if r["post_lc_retest_calls"] > 0]
    lc_rows = [r for r in rows if r["last_check_returns_count"] > 0]
    lc_no_retest = [r for r in lc_rows if r["post_lc_retest_calls"] == 0]
    both_measured_finish = [r for r in rows if not r["first_finish_unmeasured_targets"]]
    both_measured_local_uncertain = [
        r for r in both_measured_finish if r["first_formal_local"] == "Uncertain"]
    local_only = [r for r in rows if r["first_finish_unmeasured_targets"] == ["global"]]
    global_only = [r for r in rows if r["first_finish_unmeasured_targets"] == ["local"]]
    return {
        "n": n,
        "first_tool_counts": dict(by_first),
        "first_finish_immediate_after_one_call_n": len(immediate),
        "first_finish_immediate_by_tool": dict(immediate_by_first),
        "first_finish_immediate_one_call_by_first_tool": {
            "probe": len(immediate_probe),
            "trufor": len([r for r in immediate if r["first_finish_pre_tools"] == ["trufor"]]),
            "pim": len([r for r in immediate if r["first_finish_pre_tools"] == ["pim"]]),
        },
        "probe_only_first_finish_later_local_measured_n": len(probe_only_later),
        "probe_only_first_finish_never_local_measured_n": len(probe_only_never),
        "probe_only_first_finish_never_local_samples": [
            r["sample_id"] for r in probe_only_never],
        "first_finish_status_counts": {"%s/%s" % k: v for k, v in first_finish_status.items()},
        "first_finish_unmeasured_target_counts": dict(unmeasured_targets),
        "pre_first_formal_call_distribution": {str(k): v for k, v in sorted(pre_fv_dist.items())},
        "pre_first_formal_ge2_n": len(pre_fv_ge2),
        "pre_first_formal_ge2_samples": [r["sample_id"] for r in pre_fv_ge2],
        "pre_first_formal_ge3_n": len([r for r in pre_fv_3]),
        "pre_first_formal_ge3_samples": [r["sample_id"] for r in pre_fv_3],
        "first_formal_both_measured_n": sum(
            1 for r in rows if r["first_formal_global_status"] == "Measured"
            and r["first_formal_local_status"] == "Measured"),
        "first_formal_definite_local_without_local_n": sum(
            r["first_formal_definite_local_without_local"] for r in rows),
        "first_formal_definite_overall_without_global_n": sum(
            r["first_formal_definite_overall_without_global"] for r in rows),
        "first_finish_both_measured_n": len(both_measured_finish),
        "first_finish_both_measured_local_uncertain_n": len(both_measured_local_uncertain),
        "first_finish_both_measured_local_uncertain_samples": [
            r["sample_id"] for r in both_measured_local_uncertain],
        "last_check_returns_samples_n": len(lc_rows),
        "last_check_returns_total": sum(r["last_check_returns_count"] for r in rows),
        "post_lc_retest_samples_n": len(retest_rows),
        "post_lc_retest_calls_total": sum(r["post_lc_retest_calls"] for r in rows),
        "post_lc_retest_tools_total": dict(Counter(
            tool for r in rows for tool in (r["post_lc_retest_tools"] or []))),
        "last_check_return_no_retest_samples": [r["sample_id"] for r in lc_no_retest],
        "local_only_first_finish_n": len(local_only),
        "local_only_first_finish_samples": [r["sample_id"] for r in local_only],
        "global_only_first_finish_n": len(global_only),
        "global_only_first_finish_samples": [r["sample_id"] for r in global_only],
        "retest_delta_counts": {
            "overall": dict(Counter(r["overall_delta"] for r in retest_rows)),
            "local": dict(Counter(r["local_delta"] for r in retest_rows)),
            "both": dict(Counter(r["both_delta"] for r in retest_rows)),
        },
        "all60_delta_counts": {
            "overall": dict(Counter(r["overall_delta"] for r in rows)),
            "local": dict(Counter(r["local_delta"] for r in rows)),
            "both": dict(Counter(r["both_delta"] for r in rows)),
        },
        "retest_improved_samples": {
            "overall": [r["sample_id"] for r in retest_rows if r["overall_delta"] == "improved"],
            "local": [r["sample_id"] for r in retest_rows if r["local_delta"] == "improved"],
            "both": [r["sample_id"] for r in retest_rows if r["both_delta"] == "improved"],
        },
        "retest_worsened_samples": {
            "overall": [r["sample_id"] for r in retest_rows if r["overall_delta"] == "worsened"],
            "local": [r["sample_id"] for r in retest_rows if r["local_delta"] == "worsened"],
            "both": [r["sample_id"] for r in retest_rows if r["both_delta"] == "worsened"],
        },
        "retest_changed_noncorrect_samples": {
            "overall": [r["sample_id"] for r in retest_rows if r["overall_delta"] == "changed_noncorrect"],
            "local": [r["sample_id"] for r in retest_rows if r["local_delta"] == "changed_noncorrect"],
        },
        "rows": rows,
    }

def _message_timeline(trace: dict, trace_rec: dict) -> List[dict]:
    model_calls = sorted(
        (trace.get("metadata") or {}).get("model_calls") or [],
        key=lambda m: (m.get("turn") or 0, m.get("attempt") or 0))
    mc_idx = 0
    entries = []
    for idx, msg in enumerate(trace.get("conversations") or []):
        frm = msg.get("from")
        val = str(msg.get("value") or "")
        if frm == "gpt":
            mc = model_calls[mc_idx] if mc_idx < len(model_calls) else {}
            mc_idx += 1
            turn = mc.get("turn")
            vj = extract_verdict_json(val)
            planning = parse_planning(val)
            calls = extract_calls(val)
            finish = extract_finish_text(val)
            kind = "model"
            if vj:
                action = "formal_verdict"
                label = f"{vj.get('verdict')}/{vj.get('local_manipulation')}"
            elif finish:
                action = "finish_investigation"
                label = ""
            elif calls:
                action = "expert_call"
                label = calls[0]["tool"]
            else:
                action = "unknown"
                label = ""
            entries.append({
                "msg_index": idx,
                "turn": turn,
                "from": "gpt",
                "kind": kind,
                "action": action,
                "label": label,
                "planning": planning,
                "calls": calls,
                "finish_text": finish,
                "verdict_json": vj,
                "raw_excerpt": val[:2000],
                "raw_full": val,
            })
        else:
            if val.lstrip().startswith("{"):
                try:
                    ev = json.loads(val)
                    entries.append({
                        "msg_index": idx, "turn": None, "from": "user",
                        "kind": "evidence_token", "label": ev.get("expert") or ev.get("source"),
                        "evidence_id": ev.get("evidence_id"),
                        "raw_excerpt": val[:800],
                    })
                except Exception:
                    entries.append({"msg_index": idx, "turn": None, "from": "user",
                                    "kind": "evidence_text", "raw_excerpt": val[:800]})
            elif "LAST CHECK" in val or "一致性校验" in val:
                kind = "system_feedback"
                entries.append({
                    "msg_index": idx, "turn": None, "from": "user",
                    "kind": kind, "label": (
                        "LAST CHECK" if "LAST CHECK" in val else "一致性校验"),
                    "raw_excerpt": val[:2500], "raw_full": val,
                })
            elif "调查状态" in val:
                entries.append({"msg_index": idx, "turn": None, "from": "user",
                                "kind": "state_feedback", "label": "调查状态",
                                "raw_excerpt": val[:1200]})
            elif "调查阶段结束" in val:
                entries.append({"msg_index": idx, "turn": None, "from": "user",
                                "kind": "phase_switch", "label": "正式裁决阶段",
                                "raw_excerpt": val[:1200]})
            else:
                entries.append({"msg_index": idx, "turn": None, "from": "user",
                                "kind": "user_other",
                                "raw_excerpt": val[:800]})
    return entries


def build_label_conflicts(samples: dict, records: dict, a: dict, b: dict) -> dict:
    details = {}
    for sid, rec in records.items():
        tr = load_trace(rec)
        formal_conflict_turns = []
        for s in rec.get("investigation_snapshots") or []:
            if s.get("node") == "formal_verdict":
                if (str(s.get("candidate_local_manipulation") or "").lower()
                        == "tampered" and s.get("candidate_verdict") != "Fake"):
                    formal_conflict_turns.append({
                        "turn": s.get("model_turn"),
                        "verdict": s.get("candidate_verdict"),
                        "local": s.get("candidate_local_manipulation"),
                        "global_status": (s.get("global_investigation") or {}).get("status"),
                        "local_status": (s.get("local_investigation") or {}).get("status"),
                    })
        vv = rec.get("verdict_validation") or {}
        check_hist = vv.get("checks") or []
        nonpass = [c for c in check_hist if c.get("status") != "pass"]
        if formal_conflict_turns or nonpass or rec.get("verdict_validation_failed"):
            details[sid] = {
                "sample_id": sid,
                "gt_overall": samples[sid]["label"],
                "gt_local": samples[sid]["local_manipulation"],
                "final": [rec.get("verdict"), rec.get("local_manipulation")],
                "order": rec.get("executed_order"),
                "model_turns": rec.get("model_turns"),
                "turn_budget": (rec.get("phase_protocol") or {}).get("turn_budget"),
                "expert_calls": rec.get("expert_calls"),
                "expert_budget": (rec.get("phase_protocol") or {}).get("turn_budget", {}).get("expert_calls_limit")
                if isinstance((rec.get("phase_protocol") or {}).get("turn_budget"), dict) else None,
                "phase_formal_verdict_count": rec.get("phase_formal_verdict_count"),
                "phase_pure_verdict_rewrites": rec.get("phase_pure_verdict_rewrites"),
                "phase_finish_count": rec.get("phase_finish_count"),
                "phase_last_check_returns": rec.get("phase_last_check_returns_to_investigation"),
                "phase_post_last_check_retests": rec.get("phase_post_last_check_retests"),
                "verdict_validation_status": vv.get("status"),
                "verdict_validation_failed": rec.get("verdict_validation_failed"),
                "verdict_validation_checks": check_hist,
                "synthesis_status": rec.get("synthesis_status"),
                "synthesis_failure_reason": rec.get("synthesis_failure_reason"),
                "formal_conflicts": formal_conflict_turns,
                "last_check_checks": rec.get("last_check_checks"),
                "last_check_unresolved": rec.get("last_check_unresolved"),
                "joint_verdict_issues": rec.get("joint_verdict_issues"),
                "phase_transitions": rec.get("phase_transitions"),
                "timestamp": (tr.get("metadata") or {}).get("session_timestamp"),
                "timeline": _message_timeline(tr, rec),
                "probe_score": rec.get("probe_score"),
                "trufor_score": rec.get("trufor_score"),
                "expert_candidates": [
                    canon_candidate(c) for c in
                    (((tr.get("metadata") or {}).get("candidate_adoption_audit") or {}).get("candidates") or [])
                ],
            }
    # Include B/A non-pass validation records for cross-arm context.
    cross = {}
    for arm, recs in (("A", a), ("B", b)):
        arr = []
        for sid, rec in recs.items():
            vv = rec.get("verdict_validation") or {}
            checks = vv.get("checks") or []
            if vv.get("status") not in (None, "pass") or any(
                    c.get("status") != "pass" for c in checks):
                arr.append({
                    "sample_id": sid,
                    "final": [rec.get("verdict"), rec.get("local_manipulation")],
                    "validation_status": vv.get("status"),
                    "verdict_validation_failed": rec.get("verdict_validation_failed"),
                    "checks": checks,
                    "synthesis_status": rec.get("synthesis_status"),
                })
        cross[arm] = arr
    # Other C unresolved coverage / accepted issues
    unresolved_c = []
    for sid, rec in records.items():
        if rec.get("last_check_unresolved") or (
                (rec.get("coverage_check") or {}).get("status") in ("failed", "not_corrected")):
            unresolved_c.append({
                "sample_id": sid,
                "final": [rec.get("verdict"), rec.get("local_manipulation")],
                "synthesis_status": rec.get("synthesis_status"),
                "verdict_validation_failed": rec.get("verdict_validation_failed"),
                "last_check_unresolved": rec.get("last_check_unresolved"),
                "joint_verdict_issues": rec.get("joint_verdict_issues"),
                "coverage_check_status": (rec.get("coverage_check") or {}).get("status"),
                "last_check_checks": rec.get("last_check_checks"),
            })
    return {"conflict_records": details,
            "focus_sample": "columbia__canong3_kodakdcs330_sub_13__edited",
            "other_c_conflicts": {
                sid: v for sid, v in details.items()
                if sid != "columbia__canong3_kodakdcs330_sub_13__edited"},
            "cross_arm_nonpass_validation": cross,
            "c_unresolved_coverage_or_validation_records": unresolved_c}

ISSUE_MATRIX = [
    {
        "issue_id": "I-01",
        "category": "A",
        "secondary_categories": ["B"],
        "problem": "finish_investigation 可绕过目标覆盖/证据状态检查直接进入正式裁决，LAST CHECK 仅事后补救；且 coverage issue 去重后允许同一未解决问题被接受",
        "cases": ["genimage__Midjourney__303_midjourney_198__q95（probe-only finish 两次，LAST CHECK 后不补测，local_uncertain_without_trufor 仍 synthesis completed/final local Uncertain）",
                  "34/60 首调 PROBE 后仅 1 次调用即 finish（其中 33/34 被 LAST CHECK 拉回补测）",
                  "2/60 首调 TruFor 后仅 1 次调用即 finish（columbia sub11/sub04 edited，均为强 TruFor 0.99+ 正确 Tampered，属合理提前结束）"],
        "code_refs": ["state_machine/controller.py:4040-4090（finish_investigation 无条件切换 verdict）",
                      "state_machine/controller.py:5773-5785（coverage issue_key 去重）",
                      "state_machine/controller.py:6517-6525（last_check_unresolved 但仅记录）",
                      "state_machine/controller.py:7814-7824（仅 verdict_validation_failed 等 skip）",
                      "utils/coverage.py:188-262（overall schema coverage 未检查 Uncertain+未测整体；local uncertain 重复可绕过）"],
        "reason": "提示虽说局部独立调查，但控制器允许 finish 在所有目标未测/仍有 Uncertain 时直接进入 verdict；LAST CHECK issue 以 evidence_key 去重，模型重复同一 finish 后不再发送反馈，导致 Midjourney303 的未测量局部最终被接受且 synthesis 正常完成。",
        "suggestion": "A：在进入正式裁决前增加客观可验证的 finish 门控/记录（不要求改标签，只要求未测目标写明确理由或补测）；LAST CHECK 的未解决 issue 不应因重复输出而静默接受，至少标记 invalid/需强制补测或记录失败；更严禁在 coverage_check.status=failed 且未解决时静默 synthesis completed。",
        "priority": "P0",
    },
    {
        "issue_id": "I-02",
        "category": "A",
        "secondary_categories": ["B", "C"],
        "problem": "最终标签冲突一致性门在 turn_budget 边界耗尽，LAST CHECK coverage rewrite 与最终 validation feedback 重复消耗裁决轮次，无预留纠正轮/安全降级",
        "cases": ["columbia__canong3_kodakdcs330_sub_13__edited（4 次 formal verdict，turn9 budget_exhausted，validation_failed=true，synthesis skipped_invalid_verdict）",
                  "B 同类失败 3 例：columbia sub19 edited、Glide、eb016 original（均 Uncertain/Tampered + budget_exhausted）"],
        "code_refs": ["state_machine/controller.py:6415-6465（final validation gate，仅在 model_turn_count<turn_budget 时重写，否则 failed budget_exhausted）",
                      "state_machine/controller.py:5773-5785 / 5930-5970（LAST CHECK coverage review 可在最终 validation 前消耗 rewrite 轮）",
                      "state_machine/controller.py:7814-7824（verdict_validation_failed -> synthesis skipped_invalid_verdict）"],
        "reason": "sub13 先因 coverage_review 触发纯重写（turn4）与 closing_gap 返回补测（turn5-7：probe），再用两轮 formal verdict（turn8/9）；turn9 才触发 final validation，已无模型轮次，直接记 budget_exhausted。一致性检查本身检测正确，但执行顺序/预算未给硬约束纠正留额度。",
        "suggestion": "A：为最终一致性校验预留专用纠正轮（或在进入 LAST CHECK 前优先结算 hard consistency gate）；若预算耗尽仍冲突，应定义明确安全降级/无效裁决处理（例如降级为 Uncertain/Uncertain 或标记需人工复核，而不是保留非法组合并跳过 synthesis）；避免同一标签冲突被 coverage_review 与 final validation 重复计费。",
        "priority": "P0",
    },
    {
        "issue_id": "I-03",
        "category": "A",
        "secondary_categories": ["C"],
        "problem": "候选区域 grounding 只要求 suspicious_regions 引用局部 evidence_id；evidence_id 回退匹配不校验 bbox 重叠/高响应，非强候选可用视觉叙述通过 LAST CHECK 重写",
        "cases": ["genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95（最终 bbox [580,130,900,550] 与 PIM 高响应 c1 [141,634,628,892] 及 TruFor c4/c5 均不重叠，请求区域 PIM 为零响应，但仍以 evidence_id 回填通过）",
                  "state_machine/controller.py:391-405（_cited_local_candidates evidence_id 回退匹配全部候选）",
                  "columbia sub13 edited 之外多个非强候选/弱同区在 LAST CHECK 后维持 Tampered（62b、dfe5、016 original）"],
        "code_refs": ["state_machine/controller.py:391-405（_cited_local_candidates）",
                      "state_machine/controller.py:710-744（tampered_without_local_region / tampered_without_strong_candidate）",
                      "state_machine/controller.py:5586-5610（非强候选只发 rewrite_only 提示，不强制改变）"],
        "reason": "9e37 最终区域 [580,130,900,550] 对 PIM 实际高响应/请求区域与 TruFor 候选的最大 IoU 为 0 或极低，但最终 region 同时引用 E-f39d（PIM）/E-2a76（TruFor），evidence_id 回退把所有同证据候选都视作 cited，tampered_without_local_region 通过；local_closing 仅提示 tampered_without_strong_candidate，模型用视觉叙述重写即被接受。",
        "suggestion": "A：grounding 检查应同时验证最终 bbox 与 cited candidate/实际高响应区域的位置重叠或 PIM requested/high response 一致性，不应仅凭 evidence_id 集合匹配所有候选；非强候选且最终 bbox 无任何同区高响应时，应拒绝/要求降级（或标为人工复核），而不是只改写文字即可通过。",
        "priority": "P0",
    },
    {
        "issue_id": "I-04",
        "category": "A",
        "secondary_categories": ["B"],
        "problem": "缺少可见水印/非内容结构与候选 bbox 的客观核验；水印强候选可被采纳，且模型可文本否认可见水印",
        "cases": ["eb_gen_081_ostrich__original（c1 强 TruFor 0.873/0.805 + PIM 0.902 正落在右下角 Parti ImagenSR 水印；模型 planning 已提到水印但仍采纳）",
                  "eb_gen_026_bird__original（c2 TruFor 0.889/0.656 + PIM 0.818 落在右下角 Imagen 水印；最终文本称无水印）",
                  "eb_gen_016_letter_style_real__original（c1 0.896/0.655 落在 Imagen 水印；模型把水印当编辑）"],
        "code_refs": ["state_machine/candidate_policy.py:135-157（水印排除仅靠自然语言提示，无客观检测）",
                      "state_machine/controller.py:650-744（_local_closing_gap 不检查实际结构/水印）",
                      "mllm/message_builder.py:1532-1550（synthesis 提醒不得把水印当编辑，但生成时未受约束）"],
        "reason": "控制器/提示词目前全靠 MLLM 自己识别水印并写排除依据；模型在 081 初始观察已识别水印，仍因强 TruFor+同区规则采纳；在 026/016 直接漏识/误把水印当后期添加。没有任何客观步骤验证候选是否落在水印/logo 区域。",
        "suggestion": "A/B：工程侧可接入离线水印/文字检测或记录模型自述的水印位置并在候选核验阶段强制比对；提示侧加入显式“若候选与可见水印/logo/时间戳重叠，必须排除该候选，生成器水印不是局部编辑；不得只凭无可见水印这句话否认实际水印”；把 EditBench original 水印案例加入 few-shot/说明。",
        "priority": "P1",
    },
    {
        "issue_id": "I-05",
        "category": "B",
        "secondary_categories": ["C"],
        "problem": "深判 CN_DEEP 证据融合文本允许非强同区‘有效响应可相互加强（不要求最高分档）’且 PIM 独立强响应可独立支持 Tampered，缺少‘非强不能仅凭无反证升级’约束；与 legacy CN 的谨慎规则不一致",
        "cases": ["genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95（TruFor 0.840/0.474 + PIM 0.853，IoU 0.722，非强双专家升级为 Tampered；A/B 正确 Not tampered）",
                  "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95（PIM 独立强 0.925 在自拍前景手臂，TruFor 无同区支持，升级 Tampered；A/B 正确 Not tampered）",
                  "mnw__Fake__ByteDance_Seedream_v4...dfe536...（PIM 0.955 + TruFor 0.719/0.337，IoU 0.412 合并升级，B 已 FP/A 避免）",
                  "正例 tradeoff：eb_gen_081_ostrich__edited（非强同区 c1 .746/.474 + PIM .804，真实编辑）、eb016_edited（.786/.432 + .810，真实花朵插入）与 63067_edited（PIM-only 强 .941，真实头盔编辑）"],
        "code_refs": ["state_machine/candidate_policy.py:131-157（CANDIDATE_EVIDENCE_POLICY_CN_DEEP，尤其 144-149 行 PIM 独立强/同区有效互证不要求最高分档）",
                      "state_machine/candidate_policy.py:101-124（legacy CN 有‘没有找到自然结构解释不能把弱证据升级为强证据’，CN_DEEP 未保留该句）",
                      "state_machine/evidence_tokenizer.py:819-838（candidate note 同样允许 non-strong + valid evidence；strong candidate 只是标记）",
                      "mllm/message_builder.py:490-560（DEEP_PIM_GUIDANCE 允许强 PIM 独立支持）"],
        "reason": "CN_DEEP 为了改善 §14.151 的采纳，显式削弱了强档门槛（同区有效可加强、不要求最高分档；PIM 强独立支持）但没有同时加入‘双非强/无具体内容正证不得升级’的防线；模型在 62b/dfe5/Firefly 正好利用这些句子过度采纳。若简单改成‘非强一律拒绝’，会损失 eb081/eb016 edited 等真实编辑正例（见 tradeoff），说明需要条件化/语义化而非再堆一条绝对阈值。",
        "suggestion": "B（小幅）：在 CN_DEEP 精确补回反例约束——非强双专家或 PIM-only 强候选仅凭‘没有同区反证’不足以升级；必须同时满足至少一项强档或提供具体可见内容编辑正证（不是泛自然/无痕迹）。不要重复 §14.144/§14.150 整体改写全部提示词的做法；保留已有效的强同区/水印排除片段，只针对该冲突句做最小修改并做 16 图回归。",
        "priority": "P1",
    },
    {
        "issue_id": "I-06",
        "category": "B",
        "secondary_categories": ["C"],
        "problem": "停止/双目标提示内部冲突：‘两个问题均需独立调查’ vs ‘no requirement to measure both dimensions or call PIM’，且 finish 允许目标未测仅说明理由",
        "cases": ["genimage__Midjourney__303_midjourney_198__q95（probe 后两次 finish，local Unmeasured，最终 local Uncertain）",
                  "mnw__Real__DIV2K_valid_HR__0824__q95（local trufor+pim 两次后直接 finish，probe 从未调用；最终 Uncertain/Uncertain）",
                  "genimage__Real__9e373e39...（无 probe，local 误判 Tampered）；genimage__Real__3aac7d1b...（无 probe，final Uncertain/Uncertain）",
                  "34/60 首调 PROBE 后仅 1 次调用即 finish；24/60 首裁前无局部测量却给明确局部标签；19 条 continue_needed_but_finished 审计"],
        "code_refs": ["mllm/message_builder.py:1057-1077（_INVESTIGATION_STRUCTURE_B 允许无有效测量仍停止 + _INVESTIGATION_RULE_1 ‘no requirement to measure both dimensions or call PIM’）",
                      "mllm/message_builder.py:467-480 / 1026-1034（首调局部/双目标用户请求）",
                      "utils/coverage.py:218-262（只检查 Real+未测整图/local definite 或 uncertain+未测局部；不检查 Uncertain 总体+未测整图）",
                      "mllm/message_builder.py:736-750（RULES 说若 unresolved question material 且 tool 可用应调用，但允许 single-tool conclusion）"],
        "reason": "用户请求要求两个目标独立调查，但调查阶段规则明确无最低调用数与无测量两维义务；finish 结构允许目标未测带理由停止；覆盖检查又漏掉 overall=Uncertain 且未测整图的情况，造成 0824/3aac 等 local-only 停止无人拦截，以及 34 次 probe-only premature finish 尝试。Midjourney 的重复 finish 还因 issue 去重被接受。",
        "suggestion": "B：统一停止语义——保留‘强局部证据充分时可不调 PIM/PROBE’的合理提前结束（如 2 例单 TruFor edited 0.99），但将‘至少一个目标完全未测且可调用’与‘已知强证据足够’区分；明确局部未测不能写成 Not tampered/未调查，且 finish 理由必须逐项说明每个未测目标；去掉或限定 no requirement to measure both dimensions。工程侧对 Uncertain 且整图未测同样触发 coverage 提示。",
        "priority": "P0",
    },
    {
        "issue_id": "I-07",
        "category": "C",
        "secondary_categories": ["B"],
        "problem": "模型对极低 PROBE 与局部 Tampered→Fake 规则的指令遵循失败：反复以 PROBE 低分否决总体 Fake，导致标签冲突/预算耗尽",
        "cases": ["columbia__canong3_kodakdcs330_sub_13__edited（PROBE 6.3e-05，TruFor 0.946/0.924 + PIM 0.927 同区 IoU 0.878；4 次 formal verdict Uncertain/Tampered，引用规则后仍写‘无法改为 Fake’，validation_failed budget_exhausted）",
                  "B 3 例同型失败（sub19 edited、Glide、eb016 original）；C eb016 original B失败C仍FP"],
        "code_refs": ["state_machine/candidate_policy.py:85-88（when local Tampered, overall MUST Fake）",
                      "mllm/message_builder.py:765-782（明确 MUST Fake / do not write overall Uncertain while local Tampered）",
                      "mllm/message_builder.py:1520-1525（PROBE 低分但局部编辑支持时，总体为假依据是局部编辑）",
                      "state_machine/controller.py:638-648（_final_validation_feedback 再次明确规则）"],
        "reason": "提示词与反馈至少 5 处明确规则，模型仍把 PROBE 低分当总体 Fake 的否决项，并忽略‘局部 Tampered 足以支持 Fake、PROBE 低分与局部编辑兼容’。这是模型自身规则理解/组合推理与指令遵循缺陷（C），不是信息不足；但长提示中重复规则、局部/总体措辞可能稀释关键硬约束（B 次要）。",
        "suggestion": "C：SFT 需要专门正反例监督这个推理链（低 PROBE+强局部 Tampered→最终 Fake；仅当局部 Tampered 证据被具体反证降级时才改 Uncertain/Not tampered），监督输出为 formal verdict 前的 reasoning+JSON 及 validation 纠正轮。B：在正式裁决 schema/系统提示末尾放简短硬规则提醒（不要继续加长全文），并确保反馈直接引用该条。A：见 I-02 预留纠正轮/安全降级。",
        "priority": "P0",
    },
    {
        "issue_id": "I-08",
        "category": "C",
        "secondary_categories": ["B"],
        "problem": "模型跨区证据混用/坐标错配与视觉幻觉：在专家未支持区域以视觉叙述采纳 Tampered；把区外高响应说成与请求区域内容相关",
        "cases": ["genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95（请求 bbox 标为黄椅实际覆盖白椅；PIM 高响应在黄椅/区外；TruFor 非强；仍凭‘黄椅悬浮’视觉判 Tampered，最终区域无任何工具高响应）",
                  "eb_gen_026_bird__original（PIM 请求中央鸟形，未确认；最终用水印 c2 强候选但文本称无水印）",
                  "mnw__Fake__Adobe_Firefly...（忽略手臂自然内容，PIM-only 独立强当编辑）"],
        "code_refs": ["state_machine/candidate_policy.py:148-152（不同区分别评价、禁止区域外峰值当请求区证据）",
                      "mllm/message_builder.py:490-520（PIM 证据说明）",
                      "state_machine/evidence_tokenizer.py:873-874（pim_region_check 已投递 requested/actual/independent，模型仍有上述误用）"],
        "reason": "证据投递已给 model pim_region_check（请求区均值≈0.0019/0高响应）、TruFor 非强候选与原图 crop/heatmap，但模型在视觉叙述与工具证据冲突时选择视觉‘悬浮椅子’推断，并错配坐标。说明是模型空间 grounding/证据整合能力不足，而非投递缺失（B 仅文本强调可更明确）。",
        "suggestion": "C：SFT 正反例应监督每轮局部证据解释：准确引用 bbox、区分请求区域/区外独立候选/峰值，当两工具均不在最终区域高响应时禁止 Tampered；训练空间坐标一致性与‘工具非支持→Uncertain/Not tampered’行为。",
        "priority": "P1",
    },
    {
        "issue_id": "I-09",
        "category": "C",
        "secondary_categories": ["B", "D"],
        "problem": "模型对强 TruFor 证据的选择性采纳/校准不一致：同为强候选，SD15/水印接受、eb70/e283 真实图以‘画面自然’拒绝且不调 PIM；对非强同区按情境选择性升级",
        "cases": ["genimage__SD15__836...（强 TruFor 0.776/0.650 接受→FP）vs genimage__Real__eb70b946...（0.773/0.858 拒绝→正确 Not tampered，无 PIM）、genimage__Real__e283...（0.780/0.857 拒绝→正确）",
                  "eb70/e283 最终文本以企鹅/岩石自然、无可见痕迹否决强响应，与提示‘画面自然不是具体同区反证’相悖但反而避开 FP",
                  "mnw__Real__DIV2K_valid_HR__0808（TruFor 0.833/0.363 低可靠，拒绝且 LAST CHECK 建议 PIM 后仍不调）"],
        "code_refs": ["state_machine/candidate_policy.py:141-146（强 TruFor 响应+高可靠性且无具体反证可独立支持；画面自然/无痕迹不是反证）",
                      "state_machine/controller.py:5500-5550（LAST CHECK local_closing 仅在已测局部且某些 issue 时触发）",
                      "mllm/message_builder.py:530-560（仅可见结构可解释热区）"],
        "reason": "规则要求强可靠 TruFor 在无具体可见结构反证时支持 Tampered，但模型对 eb70/e283 用‘自然外观/无可见痕迹’当作反证（违反提示）而得到正确结果；对 SD15/水印则严格遵守强档规则却产生 FP。说明模型并未真正执行统一证据标准，而是依赖主观自然感，导致规则不可预期。",
        "suggestion": "C：SFT 需要用成对反例/正例训练‘强候选但位于正常生成/自然对象’与‘强候选位于真实编辑’的区分；如果保留强档可独立规则，应训练模型在无具体可见结构反证时保持一致，或引入 PIM 复核边界强候选。B：可考虑在提示中补充‘自然/无可见痕迹既不是反证也不是支持；不能选择性用自然性否决强候选’，但已有类似句，避免重复堆叠。",
        "priority": "P2",
    },
    {
        "issue_id": "I-10",
        "category": "C",
        "secondary_categories": ["B"],
        "problem": "已有充分证据仍进行价值有限的补测：11 例在强 TruFor 候选已出现后仍调用 PIM，其中多例 PIM 仅同区确认/未改变结论或未解决真实缺口",
        "cases": ["11 例强 TruFor 后调 PIM：44747 edited、41587 edited、sub19 edited、sub18 edited、sub13 edited、eb081 original/edited、eb026 original/edited、eb016 original、024 original（详见 summary strong_before_pim）",
                  "41587 edited/sub19 edited 强 TruFor 0.877/0.777、0.988/0.981 已足够仍调 PIM；sub13 强 TruFor+PIM 后仍缺 PROBE；eb081 original 强 TruFor 后调 PIM 只强化错误"],
        "code_refs": ["mllm/message_builder.py:736-750（RULES 允许单工具结论；未强制 PIM）",
                      "state_machine/candidate_policy.py:143-146（强 TruFor 可独立支持，无需先肉眼可见）",
                      "mllm/message_builder.py:490-520（PIM 引导强调独立候选/同区确认但未要求必要时才调）"],
        "reason": "提示已明确不要求全部调用、强 TruFor 可独立支持，但模型仍出于‘确认完整性’调用 PIM；这部分属于 C（自主成本价值判断不足），不是控制器强制。",
        "suggestion": "C（SFT 可选）：以强 TruFor 已足够且 PIM 仅同区重复为例，训练在强候选充分时直接 finish 的停止行为；保留真实需要 PIM 的案例（如 TruFor 非强/可靠性低、水印需要独立候选、PIM 定位改善 67476）作正例。",
        "priority": "P3",
    },
    {
        "issue_id": "I-11",
        "category": "D",
        "secondary_categories": ["C"],
        "problem": "专家能力/数据局限：水印、生成人脸/前景身体、自然显著物体、真实照片结构在 TruFor/PIM 上产生高响应；EditBench original 自带生成水印但局部真值为 Not tampered",
        "cases": ["水印：eb081/026/016 original（TruFor .873/.889/.896，PIM 同区或合并 .818-.902）",
                  "生成前景/人脸：Firefly 手臂 PIM .925、dfe5 人脸 PIM .955、SD15 镜框 TruFor .776/.650",
                  "自然主体：62b 鲸鲨 TruFor .840/.474+PIM .853（IoU .722）、9e37 黄椅 PIM .817、0808/0858 真实照片 TruFor 弱高响应"],
        "code_refs": ["state_machine/candidate_policy.py:100-105（强档固定阈值）",
                      "states/experts not modified by §14.153（experts/trufor.py, experts/pim.py）",
                      "state_machine/candidate_regions.py:39-46（候选 bbox/掩码定义）"],
        "reason": "这些高响应并非模型数值误读，而是检测器对水印/生成伪影/显著物体的固有响应或数据标签边界（EditBench original 生成水印属于原图而非局部编辑）。仅靠提示/SFT不能消除检测器本身的误报分布，至少需要接受 abstain/人工复核或改进专家校准/水印抑制。",
        "suggestion": "D：保留为专家局限/数据边界：在评测中区分 edit-bench watermark 与真实编辑；对水印区域可考虑专家后处理/掩膜（需另开受控实验，本轮不改专家）；SFT 只能教模型结合图像内容拒绝这些高响应，不可把专家输出当标签。不要重复尝试通过提示阈值/强制三专家解决专家误报（§14.144/14.147/14.150 已证伪）。",
        "priority": "P2",
    },
    {
        "issue_id": "I-12",
        "category": "A",
        "secondary_categories": [],
        "problem": "记录/可观测性缺口：正式裁决/复核单独耗时未记录；评价需依赖外部离线脚本才能发现标签冲突/停止矛盾",
        "cases": ["A/B/C 60图均无 formal_verdict_elapsed_s/review_elapsed_s 字段（§14.152 报告已注）；C full60 19 条文字-动作矛盾与 sub13 4次 formal verdict 仅在 trace/records 离线重建"],
        "code_refs": ["state_machine/controller.py:3500-3600（phase 统计字段未含分阶段 elapsed）",
                      "§14.152 analysis/run_provenance.json 与 report.md §4.1（字段可用性）"],
        "reason": "控制器只记录 investigation_elapsed_s/synthesis_elapsed_s/total；last_check/formal verdict 的轮次/时间未单独落盘，导致线上质量/成本审计需要事后解析 trace；本轮无法给出正式裁决/复核分阶段耗时。",
        "suggestion": "A（低成本工程修复）：记录每个 phase/context 的 elapsed_s、turn 数、validation/retry 次数；将 last_check_unresolved/verdict_validation_failed 作为明确观测指标输出；不影响模型行为。",
        "priority": "P2",
    },
]

PRIOR_ATTEMPTS = [
    ("§14.144 深判局部裁决语义统一", "减少局部弃权但局部 Tampered 检出 12→8/18、IoU 下降、总体 53→49，证明仅重写语义/强候选措辞会使模型整体更保守或更激进，不能解决专家误报/采纳校准。"),
    ("§14.146 调查-裁决阶段分离", "总体 14→13、成本上升、LAST CHECK 补测反增；阶段协议本身不能阻止首位专家后过早 finish。"),
    ("§14.147 双调查目标与结束策略", "全60复测 §14.149 显示机械三专家仍 90%、标签冲突3例；强制/细化 finish 文本未减少成本或提升判断。"),
    ("§14.148 PIM 必要性离线分析", "指出机械 PIM 比例高、理由常非具体；但仅离线建议未改变运行时。"),
    ("§14.150 首调/停止优化", "局部首调倾向提升、部分停止/审计改善，但局部检出/FP/IoU/both 明显退化，LAST CHECK 被动补测上升；说明只调提示/首调不能兼顾召回与精确。"),
    ("§14.151 局部证据采纳与融合+审计修复", "强 TruFor/双专家采纳率、IoU 提升，但全60 C 未编辑局部FP 8/42（A3/B6）、新增水印/自然/PIM-only FP，且仍有 validation failure/提前 finish；进一步加长提示可能稀释硬约束。"),
    ("§14.152 完整60评测", "确认 C 相比 B 总体/局部/both/IoU/采纳提升但相对 A 总体/局部仍退化；8 FP、1 validation failure、19 审计矛盾、24/60 首裁前无局部测量却给明确局部。"),
]

SFT_PLAN = [
    {
        "sft_id": "S-01",
        "target_issue": "I-07 低 PROBE 与局部 Tampered→Fake 标签冲突",
        "positive_examples": "低/中 PROBE（含 <0.2）+ 强同区局部 Tampered（TruFor≥0.75且可靠性≥0.60 或双专家同区/局部编辑证据充分）→ reasoning 明确 PROBE 低分只削弱整图生成嫌疑、不否决局部编辑；verdict=Fake, local=Tampered；suspicious_regions 保留真实候选 bbox/evidence_id。可用其他生成/编辑任务的独立证据构造，不把原60/200纳入训练。",
        "negative_examples": "模型把低 PROBE 当总体 Fake 否决，固定输出 Uncertain/Tampered、重复同样理由拒绝修正；或把低 PROBE+弱局部证据错升为 Tampered。配对正例还包括局部 Tampered 被具体同区反证排除时应降级局部与总体，而不是机械套 Fake。",
        "supervise_turns": "局部证据返回后的 planning/reasoning；首次 finish_investigation；正式 verdict 的 reasoning+JSON；validation 纠正轮（当最终反馈指出 local_tampered_overall_not_fake 时，下一轮输出必须合法）。",
        "desired_behavior": "把局部 Tampered 与总体 Fake 的逻辑蕴含当硬约束，同时完整识别 PROBE 低分与真实拍摄后局部编辑兼容；若不同意局部 Tampered 必须以具体同区反证降级局部，而不是用低 PROBE 否决。",
        "do_not_learn": "不要学习在每轮机械添加规则复述或冗长套话；只监督关键推理与正确标签。",
        "priority": "P0",
    },
    {
        "sft_id": "S-02",
        "target_issue": "I-05/I-08/I-09/I-11 局部证据采纳、跨区融合与专家误报校准",
        "positive_examples": "（a）真实编辑且专家同区强候选：双强同区（44747/sub19/41587 类）、单 TruFor 强（sub04/sub11 类）、PIM-only 强真实替换（63067 类但需内容证据）、非强同区真实花朵插入（eb016_edited 类，需可见内容正证）；（b）弱/非强证据正确转 Uncertain/Not tampered（62b/dfe5/Firefly/eb70/e283 类）；（c）水印/非目标结构强候选正确排除但保留其他独立内容候选（eb081/eb026 edited 类）。",
        "negative_examples": "（a）强候选落在可见水印/logo/时间戳区域却采纳 Tampered（081/026/016 original 类）；（b）PIM-only 强响应落在生成图正常前景手臂/人脸/自然主体（Firefly/dfe5/62b 类）；（c）请求区域 mean≈0/高响应为0，却用区外峰值/PIM 独立候选替代请求区域并声称同区（9e37 类）；（d）两非强候选仅凭‘无反证’升级 Tampered（62b 类）；（e）把 PIM peak/高响应占比当成 PIM 强档（016 original 类）。",
        "supervise_turns": "每次 TruFor/PIM 返回后的第一轮 planning 或 reasoning（证据解释）；finish_investigation 的停止理由；正式 verdict 的 suspicious_regions/bbox 与 reasoning；LAST CHECK 反馈后的重写轮。",
        "desired_behavior": "准确读取 own-region 响应/可靠性/strong_candidate/per_source/overlap/pim_region_check；区分请求区域、区外独立候选与全图峰值；最终 bbox 必须对应实际被采纳的同区证据；强同区/真实内容证据可采纳，非强、无同区、自然生成伪影、水印/结构可解释、先验（普通手臂/人脸/鲸鲨身体）应拒绝或 abstain；不因‘画面自然/无痕迹’否决强专家证据，也不因‘无反证’升级弱证据。",
        "do_not_learn": "不要把专家输出机械映射为标签；不要学习未经验证的编辑过程/水印添加等措辞；不要用测试集样本及其近重复图。",
        "priority": "P1",
    },
    {
        "sft_id": "S-03",
        "target_issue": "I-01/I-06 停止条件、双目标覆盖与主动补测",
        "positive_examples": "（a）合理提前结束：强 TruFor（sub04/sub11 类）或明确整图+局部证据充分时直接 finish 并说明两个目标状态；（b）应先补测再 finish：仅 PROBE 测完 local 未测且可调用时 call TruFor/PIM，而非先 finish；仅 local 证据且 overall 未知 (0824 类) 可调用 PROBE 或明确说明为何不需要；TruFor 非强/可靠性低且局部疑点未解时主动选 PIM；TruFor 已强且充分时不机械调 PIM。",
        "negative_examples": "（a）首调 PROBE 后无局部测量就 finish（Midjourney303 类）或重复相同 finish 忽略 LAST CHECK；（b）局部 TruFor+PIM 不一致仍无 PROBE 直接 finish（0824/3aac 类）；（c）强 TruFor 已足够仍为补全调 PIM（11 例强 TruFor 后 PIM 类）；（d）文字称‘局部尚未测量/仍需确认’却输出 finish_investigation 或 verdict（19 条审计事件）。",
        "supervise_turns": "finish_investigation 动作输出及其 reason；首个专家返回后下一步动作（call vs finish）；LAST CHECK 返回调查后的下一轮动作；不应监督隐藏思维链，只监督公开 planning/reasoning 与动作标签。",
        "desired_behavior": "以‘仍有具体未解决疑点且剩余专家能提供新信息’为继续条件；finish reason 逐项说明整体/局部状态与未测原因；需要局部测量且可调用时主动调用；强证据充分时停止，不为工具完整而补测；动作与文本一致。",
        "do_not_learn": "不要学习把所有专家都调用才算完成，也不要学习在无具体疑点时因 LAST CHECK 压力机械补测。",
        "priority": "P0",
    },
    {
        "sft_id": "S-04",
        "target_issue": "I-08 空间坐标/引用一致性与跨区证据",
        "positive_examples": "模型把视觉 Suspected Region 坐标与候选 bbox 对齐（强同区 44747/sub19、单强 sub04/sub11）；PIM 区外独立候选被单独评价且最终 bbox 采用实际高响应区域（Firefly 类若为真实编辑时应指向正确区域）；watermark 等可见结构正确排除。",
        "negative_examples": "9e37：Suspected Region 标成黄椅却用白椅 bbox、PIM 高响应在区外却当作内容相关支持、最终 bbox 无高响应；eb026 original：把水印区域 c2 说成无水印；024 edited：把 TruFor 图级0.5006当局部响应（§14.152 misref案例）",
        "supervise_turns": "首轮 planning 的 Suspected Region；TruFor/PIM 返回后的证据解释；最终 verdict 的 suspicious_regions（bbox/evidence_id）与 reasoning。",
        "desired_behavior": "保持视觉区域、专家 bbox 与最终 suspicious_regions 一致；禁止用 evidence_id 回填或区外候选支撑最终区域；引用数值严格对应 own-region 均值/可靠性/peaks。",
        "do_not_learn": "不要学习仅在文本中修正坐标而不改动作/最终 bbox 的敷衍重写。",
        "priority": "P1",
    },
    {
        "sft_id": "S-05",
        "target_issue": "I-11 专家局限不应强行交给 SFT 学习",
        "positive_examples": "模型对已知专家易误报区域（水印/生成人脸/手臂/自然大物体）保持 Uncertain 或要求更强独立证据的正例；对真实编辑保持 Tampered 的正例。",
        "negative_examples": "引用专家高响应但无内容证据直接下结论的正/负例配对。",
        "supervise_turns": "证据解释与最终 verdict；不监督专家原始分数生成（不是 SFT 目标）。",
        "desired_behavior": "学会基于多证据与内容合理性校准采纳，而不是修正检测器本身；专家高响应不是标签。",
        "do_not_learn": "不要尝试通过 SFT 改专家模型输出或记忆测试图的水印位置。",
        "priority": "P2",
    },
]


def build_strong_before_pim(records: dict) -> List[dict]:
    out = []
    for sid, rec in records.items():
        tr = load_trace(rec)
        ca = (tr.get("metadata") or {}).get("candidate_adoption_audit") or {}
        cands = [canon_candidate(c) for c in (ca.get("candidates") or [])]
        strong_tf = [c for c in cands if c.get("trufor_strong")]
        if not strong_tf:
            continue
        trs = rec.get("phase_turn_records") or []
        eff = [t for t in trs if t.get("action_type") == "expert_call"
               and t.get("call_outcome", "measured") != "duplicate_skipped"]
        tf_turn = next((t.get("turn") for t in eff if t.get("tool") == "trufor"), None)
        pim_turns = [t.get("turn") for t in eff if t.get("tool") == "pim"]
        if tf_turn is None or not pim_turns:
            continue
        after = [x for x in pim_turns if x is not None and x > tf_turn]
        if not after:
            continue
        pim_turn = after[0]
        mc = {m.get("turn"): m for m in ((tr.get("metadata") or {}).get("model_calls") or [])}
        raw = (mc.get(pim_turn) or {}).get("raw_output") or ""
        planning = parse_planning(raw)
        calls = extract_calls(raw)
        pim_rc = rec.get("pim_region_check") or {}
        final_regions = rec.get("suspicious_regions") or []
        fbbox = final_regions[0].get("bbox") if final_regions else None
        strong_best = max(strong_tf, key=lambda c: (c.get("trufor_response") or 0))
        iou_final = bbox_iou(fbbox, strong_best.get("bbox"))
        same_region_confirm = bool(
            strong_best.get("dual_same_region") or any(
                d.get("candidate_id") == strong_best.get("candidate_id")
                for d in cands if d.get("dual_same_region")))
        out.append({
            "sample_id": sid,
            "first_tool": rec.get("first_tool"),
            "order": rec.get("executed_order"),
            "final": [rec.get("verdict"), rec.get("local_manipulation")],
            "strong_tf_candidate": strong_best,
            "trufor_turn": tf_turn,
            "pim_turn": pim_turn,
            "pim_planning_fields": planning,
            "pim_call_bbox": calls[0]["bbox"] if calls else None,
            "pim_requested_region": pim_rc.get("requested_region"),
            "pim_independent_candidates": pim_rc.get("independent_candidates"),
            "pim_candidate_response": strong_best.get("pim_response"),
            "same_region_confirm": same_region_confirm,
            "final_bbox_iou_with_strong_tf": iou_final,
            "final_bbox_equals_strong_tf": iou_final >= 0.5,
            "final_reasoning_excerpt": (rec.get("reasoning") or "")[:700],
            "pim_planning_uses_completion_reason": any(
                x in (raw or "") for x in ("确认", "复核", "完整", "独立候选", "定位")),
        })
    return out


def build_audit_events(records: dict) -> List[dict]:
    if not C_AUDIT_EVENTS.exists():
        return []
    ev = load_json(C_AUDIT_EVENTS)
    rows = []
    c_full = (ev.get("full60_events") or {}).get("C") or {}
    for row in c_full.get("rows") or []:
        sid = row.get("sample_id")
        rec = records.get(sid, {})
        for e in row.get("events") or []:
            rows.append({
                "sample_id": sid,
                "turn": e.get("turn"),
                "action_type": e.get("action_type"),
                "action_tool": e.get("action_tool"),
                "category": e.get("category"),
                "match": e.get("match"),
                "messages": e.get("message"),
                "excerpt": e.get("excerpt"),
                "final": [rec.get("verdict"), rec.get("local_manipulation")],
                "last_check_returns": rec.get("phase_last_check_returns_to_investigation"),
                "post_lc_retests": rec.get("phase_post_last_check_retests"),
            })
    return rows


def build_focus_cases(records: dict, stop60: dict) -> Dict[str, dict]:
    focus_ids = [
        "mnw__Real__DIV2K_valid_HR__0824__q95",
        "genimage__Midjourney__303_midjourney_198__q95",
        "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
        "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
        "genimage__Wukong__425_wukong_image188__q95",
        "mnw__Real__DIV2K_valid_HR__0808__q95",
        "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
        "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
        "genimage__SD15__836_sdv5_00039__q95",
        "autosplice__67476__edited",
        "columbia__canonxt_kodakdcs330_sub_11__edited",
        "columbia__canong3_kodakdcs330_sub_04__edited",
    ]
    stop_map = {r["sample_id"]: r for r in stop60["rows"]}
    out = {}
    for sid in focus_ids:
        rec = records[sid]
        tr = load_trace(rec)
        turns = trace_turns(rec, tr)
        compact_turns = []
        for t in turns:
            compact_turns.append({
                "turn": t.get("turn"),
                "action_type": t.get("action_type"),
                "tool": t.get("tool"),
                "call_outcome": t.get("call_outcome"),
                "planning_fields": t.get("planning_fields"),
                "calls_in_output": t.get("calls_in_output"),
                "verdict_json": t.get("verdict_json"),
                "finish_text": (t.get("finish_text") or "")[:800],
                "reasoning": (t.get("reasoning") or "")[:800],
            })
        out[sid] = {
            "stop_row": stop_map.get(sid),
            "turns": compact_turns,
            "finish_investigation": rec.get("finish_investigation"),
            "last_check_checks": rec.get("last_check_checks"),
            "last_check_unresolved": rec.get("last_check_unresolved"),
            "reasoning": rec.get("reasoning"),
            "report": rec.get("report"),
        }
    return out


def main():
    samples, A, B, C = load_all()
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    traces_c = {sid: load_trace(rec) for sid, rec in C.items()}
    fp_ids = sorted(sid for sid, rec in C.items()
                    if rec.get("local_manipulation") == "Tampered"
                    and samples[sid]["local_manipulation"] == "Not tampered")
    assert len(fp_ids) == 8, len(fp_ids)
    # 1) FP cards + positive pairs
    fp_cards = {}
    fp_compact = {}
    cand_rows = []
    turn_rows = []
    for sid in fp_ids:
        card = sample_fp_card(sid, C[sid], traces_c[sid], samples[sid],
                              {"A": A, "B": B, "C": C})
        card["curated"] = FP_CURATED[sid]
        fp_cards[sid] = card
        fp_compact[sid] = {k: v for k, v in card.items()
                           if k not in ("turns", "expert")}
        fp_compact[sid]["expert_summary"] = {
            k: {kk: vv for kk, vv in v.items() if kk not in ("candidate_regions_token",)}
            for k, v in card["expert"].items()}
        for c in card["candidates"]:
            cand_rows.append({
                "sample_id": sid,
                "candidate_id": c.get("candidate_id"),
                "bbox_ymin_xmin_ymax_xmax": c.get("bbox"),
                "sources": c.get("sources"),
                "trufor_response": c.get("trufor_response"),
                "trufor_reliability": c.get("trufor_reliability"),
                "pim_response": c.get("pim_response"),
                "is_strong": c.get("is_strong"),
                "trufor_strong": c.get("trufor_strong"),
                "pim_strong": c.get("pim_strong"),
                "dual_same_region": c.get("dual_same_region"),
                "overlap_iou": c.get("overlap_iou"),
                "overlap_bbox": c.get("overlap_bbox"),
                "cited_in_final": c.get("cited_in_final"),
                "iou_with_final_bbox": round(c.get("iou_with_final_bbox") or 0, 4),
                "adopted_as_tampered": c.get("adopted_as_tampered"),
                "outcome_class": c.get("outcome_class"),
            })
        for t in card["turns"]:
            vj = t.get("verdict_json") or {}
            turn_rows.append({
                "sample_id": sid,
                "turn": t.get("turn"),
                "protocol_mode": t.get("protocol_mode"),
                "action_type": t.get("action_type"),
                "tool": t.get("tool"),
                "call_outcome": t.get("call_outcome"),
                "calls": t.get("calls_in_output"),
                "verdict": vj.get("verdict"),
                "local": vj.get("local_manipulation"),
                "finish_text": (t.get("finish_text") or "")[:600],
                "reasoning_excerpt": (t.get("reasoning") or "")[:600],
            })
    write_json(OUT / "fp8_analysis.json", fp_cards)
    write_fp8_per_image_csv(fp_cards, order=fp_ids)
    write_csv(OUT / "fp8_candidates.csv", cand_rows)
    write_csv(OUT / "fp8_timeline_turns.csv", turn_rows)
    # positive pairs
    pos = {}
    for sid in POSITIVE_SAMPLES:
        pos[sid] = positive_summary(sid, C[sid], traces_c[sid], samples[sid])
    for sid, card in fp_cards.items():
        for pair in card["curated"]["positive_pairs"]:
            assert pair["sample_id"] in pos, (sid, pair["sample_id"])
    write_json(OUT / "positive_pairs.json", pos)
    write_csv(OUT / "positive_pairs.csv", [
        {
            "sample_id": sid,
            "label": p["label"],
            "local_truth": p["local_truth"],
            "final_verdict": p["final_verdict"],
            "final_local": p["final_local"],
            "order": p["order"],
            "final_bbox": p["final_bbox"],
            "best_candidate_id": (p["best_candidate"] or {}).get("candidate_id"),
            "best_candidate_bbox": (p["best_candidate"] or {}).get("bbox"),
            "trufor_response": (p["best_candidate"] or {}).get("trufor_response"),
            "trufor_reliability": (p["best_candidate"] or {}).get("trufor_reliability"),
            "pim_response": (p["best_candidate"] or {}).get("pim_response"),
            "is_strong": (p["best_candidate"] or {}).get("is_strong"),
            "dual_same_region": (p["best_candidate"] or {}).get("dual_same_region"),
            "overlap_iou": (p["best_candidate"] or {}).get("overlap_iou"),
            "iou_with_final_bbox": round((p["best_candidate"] or {}).get("iou_with_final_bbox") or 0, 4),
        } for sid, p in pos.items()
    ])
    # 2) stopping 60
    stop60 = build_stop60(samples, C)
    write_json(OUT / "stop60_analysis.json", stop60)
    write_csv(OUT / "stop60_per_image.csv", stop60["rows"])
    # 3) label conflicts
    conflicts = build_label_conflicts(samples, C, A, B)
    write_json(OUT / "label_conflict_analysis.json", conflicts)
    focus = conflicts["conflict_records"]["columbia__canong3_kodakdcs330_sub_13__edited"]["timeline"]
    write_csv(OUT / "label_conflict_sub13_timeline.csv", [
        {"msg_index": e.get("msg_index"), "turn": e.get("turn"), "from": e.get("from"),
         "kind": e.get("kind"), "action": e.get("action"), "label": e.get("label"),
         "raw_excerpt": (e.get("raw_excerpt") or "")[:1800]}
        for e in focus
    ])
    # 4) strong-before-PIM and audit events
    strong_before_pim = build_strong_before_pim(C)
    audit_events = build_audit_events(C)
    write_json(OUT / "strong_before_pim.json", strong_before_pim)
    write_csv(OUT / "strong_before_pim.csv", strong_before_pim)
    write_json(OUT / "audit_continue_needed_events.json", audit_events)
    write_csv(OUT / "audit_continue_needed_events.csv", audit_events)
    # 5) issues + code/prior attempts + SFT plan + baseline recommendation
    write_json(OUT / "issue_matrix.json", {
        "issues": ISSUE_MATRIX, "prior_attempts": PRIOR_ATTEMPTS,
        "sft_plan": SFT_PLAN})
    write_csv(OUT / "issue_matrix.csv", [
        {"issue_id": i["issue_id"], "category": i["category"],
         "secondary": i["secondary_categories"], "priority": i["priority"],
         "problem": i["problem"], "cases": i["cases"], "code_refs": i["code_refs"],
         "reason": i["reason"], "suggestion": i["suggestion"]}
        for i in ISSUE_MATRIX])
    write_csv(OUT / "sft_plan.csv", [
        {"sft_id": s["sft_id"], "target_issue": s["target_issue"],
         "priority": s["priority"],
         "positive_examples": s["positive_examples"],
         "negative_examples": s["negative_examples"],
         "supervise_turns": s["supervise_turns"],
         "desired_behavior": s["desired_behavior"],
         "do_not_learn": s["do_not_learn"]}
        for s in SFT_PLAN])
    # baseline metrics from §14.152 summary
    base_summary = load_json(
        ROOT / "sft_data/deep_dual_investigation_14152_20261219/analysis/summary.json")
    base_metrics = {}
    for arm in "ABC":
        d = base_summary["metrics"][arm]["full60"]["detection"]
        base_metrics[arm] = {
            "overall_correct": d["overall_correct"],
            "overall_accuracy": d["overall_accuracy"],
            "overall_balanced_accuracy": d["overall_balanced_accuracy"],
            "local_correct": d["local_correct"],
            "local_accuracy": d["local_accuracy"],
            "both_correct": d["both_correct"],
            "unedited_local_fp": d["unedited_local_fp"],
            "edited_tampered_detected": d["edited_tampered_detected"],
            "verdict_validation_failed_n": d["verdict_validation_failed_n"],
            "synthesis_completed_n": d["synthesis_completed_n"],
            "iou_bbox_mean_edited": d["iou_bbox_mean_edited"],
            "iou_pixel_mean_edited": d["iou_pixel_mean_edited"],
        }
        ad = base_summary["adoption_full60_metrics"][arm]
        base_metrics[arm]["strong_trufor_adopted_rate"] = ad["strong_trufor_adopted_rate"]
        base_metrics[arm]["dual_same_region_adoption_rate"] = ad["dual_same_region_adoption_rate"]
        base_metrics[arm]["audit_strict_total"] = (
            base_summary["unified_text_action_audit"][arm]["full60"].get("strict_total")
            if arm in ("B", "C") else None)
        au = base_summary["metrics"][arm]["full60"]["autonomy"]
        base_metrics[arm]["first_verdict_local_measured_n"] = au.get(
            "first_verdict_local_measured_n")
        base_metrics[arm]["first_verdict_definite_local_without_local_n"] = au.get(
            "first_verdict_definite_local_without_local_n")
    baseline_recommendation = {
        "question": "是否适合将 §14.152 固定为下一阶段 SFT 的候选基线？",
        "decision": "暂不直接固定 §14.152(C) 为下一阶段 SFT 的唯一候选基线；优先完成 P0/P1 工程与最小提示修复并对原60图复测后，再评估 C-fixed 作为候选。若必须现在选定检测稳定性基线，A §14.141 正式 main 仍是总体/局部正确与 FP 更稳的参照；C 仅作改进候选/研究基线。",
        "evidence": [
            "C 完整60 总体 50/60 vs A 53/B 48；局部 38 vs A42/B33；both 35 vs A40/B31；未编辑局部FP 8/42 vs A3/B6；C 相对 A 总体/局部仍退化。",
            "C 的优势：IoU .4776/.4109 最高、强 TruFor 采纳64.7%/双专家同区65.0% 最高、比 B 总体/局部/both 提升；但未编辑FP升高，8例FP包含水印/PIM-only/非强同区/自然物体/生成伪影。",
            "C 稳定性：1例 validation_failed + synthesis skipped（B3/A0），19条 continue_needed_but_finished 审计（B10），24/60 首裁前无局部测量却给明确局部标签（B5），首裁前局部已测仅26/60（B41）。",
            "这些失败模式会作为坏示范进入SFT轨迹；必须先修工程闭环（P0）与最小提示冲突（P1），再固定候选基线。"
        ],
    }
    summary = {
        "schema": "offline_error_analysis_14153/1",
        "generated_at": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S %Z"),
        "inputs": {
            "c_records": str(C_RECORDS.relative_to(ROOT)),
            "b_records": str(B_RECORDS.relative_to(ROOT)),
            "a_records": str(A_RECORDS_GLOB.relative_to(ROOT)),
            "samples": str(SAMPLES.relative_to(ROOT)),
            "base_summary": str((ROOT / "sft_data/deep_dual_investigation_14152_20261219/analysis/summary.json").relative_to(ROOT)),
        },
        "fp8_ids": fp_ids,
        "fp8_summary": {
            "n": len(fp_ids),
            "real_photo_ids": [sid for sid in fp_ids if samples[sid]["label"] == "Real"],
            "generated_original_ids": [sid for sid in fp_ids if samples[sid]["label"] == "Fake"],
            "fp_by_arm_a_b_c": {
                arm: [sid for sid in samples
                      if (recs := {"A": A, "B": B, "C": C}[arm]).get(sid)
                      and recs[sid].get("local_manipulation") == "Tampered"
                      and samples[sid]["local_manipulation"] == "Not tampered"]
                for arm in "ABC"},
            "fp_cards_compact": fp_compact,
        },
        "positive_pairs": pos,
        "stop60": {k: v for k, v in stop60.items() if k != "rows"},
        "label_conflicts": {
            "focus_sample": conflicts["focus_sample"],
            "other_c_conflicts": {
                sid: {k: v for k, v in d.items() if k != "timeline"}
                for sid, d in conflicts["other_c_conflicts"].items()},
            "cross_arm_nonpass_validation": conflicts["cross_arm_nonpass_validation"],
            "c_unresolved_coverage_or_validation_records": conflicts[
                "c_unresolved_coverage_or_validation_records"],
        },
        "strong_before_pim": strong_before_pim,
        "audit_continue_needed_events": audit_events,
        "issue_matrix": ISSUE_MATRIX,
        "prior_attempts": PRIOR_ATTEMPTS,
        "sft_plan": SFT_PLAN,
        "baseline_metrics_14152": base_metrics,
        "baseline_recommendation": baseline_recommendation,
        "focus_cases": build_focus_cases(C, stop60),
        "artifacts": {
            "fp8_analysis_json": "fp8_analysis.json",
            "fp8_per_image_csv": "fp8_per_image.csv",
            "fp8_candidates_csv": "fp8_candidates.csv",
            "fp8_timeline_turns_csv": "fp8_timeline_turns.csv",
            "positive_pairs_json": "positive_pairs.json",
            "positive_pairs_csv": "positive_pairs.csv",
            "stop60_analysis_json": "stop60_analysis.json",
            "stop60_per_image_csv": "stop60_per_image.csv",
            "label_conflict_analysis_json": "label_conflict_analysis.json",
            "label_conflict_sub13_timeline_csv": "label_conflict_sub13_timeline.csv",
            "strong_before_pim_json": "strong_before_pim.json",
            "strong_before_pim_csv": "strong_before_pim.csv",
            "audit_continue_needed_events_json": "audit_continue_needed_events.json",
            "audit_continue_needed_events_csv": "audit_continue_needed_events.csv",
            "issue_matrix_json": "issue_matrix.json",
            "issue_matrix_csv": "issue_matrix.csv",
            "sft_plan_csv": "sft_plan.csv",
            "summary_json": "summary.json",
        },
    }
    write_json(ANALYSIS / "summary.json", summary)
    print(json.dumps({
        "fp_ids": fp_ids,
        "stop_counts": {k: stop60[k] for k in (
            "first_finish_immediate_after_one_call_n",
            "first_finish_immediate_by_tool",
            "first_finish_unmeasured_target_counts",
            "pre_first_formal_ge2_n",
            "last_check_returns_samples_n",
            "post_lc_retest_samples_n",
            "post_lc_retest_calls_total",
            "retest_delta_counts",
        )},
        "conflict_records": list(conflicts["conflict_records"].keys()),
        "strong_before_pim_n": len(strong_before_pim),
        "audit_events_n": len(audit_events),
        "written_to": str(OUT),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if "--fp8-csv-only" in sys.argv[1:]:
        regenerate_fp8_csv_only()
    else:
        main()
