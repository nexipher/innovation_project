#!/usr/bin/env python3
"""§14.204 offline G (autonomous deep B2) evidence traceability and
reasoning→report→synthesis transfer audit. Read-only; no model/expert calls."""
from __future__ import annotations
import collections, csv, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import explanation_consistency_14204_common as C
from utils.eval_metrics import project_prediction
from utils.evidence_ledger import Ledger

TOOL_RX = {
    "probe": re.compile(r"(?i)\bPROBE(?:-DINOv2)?\b"),
    "trufor": re.compile(r"(?i)\bTruFor\b"),
    "pim": re.compile(r"(?i)\bPIM\b"),
}
EID_RX = re.compile(r"\bE-[0-9a-fA-F]{8,}\b")
CID_RX = re.compile(r"(?<![A-Za-z0-9_])c\d+\b")
BBOX_RX = re.compile(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\]")
NUM_DEC_RX = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d+\.\d+(?:[eE][-+]?\d+)?%?|(?<![A-Za-z0-9_])[-+]?\d+[eE][-+]?\d+%?|(?<![A-Za-z0-9_])[-+]?\d+%")
THRESHOLD_VALS = {0.5, 0.6, 0.75, 0.9, 0.3, 0.2, 0.1, 0.25, 0.4, 0.8}


def bbox_iou_norm(a, b):
    try:
        ay0, ax0, ay1, ax1 = [float(x) for x in a]
        by0, bx0, by1, bx1 = [float(x) for x in b]
        if max(ay0, ax0, ay1, ax1) <= 1.5:
            ay0, ax0, ay1, ax1 = [x * 1000 for x in (ay0, ax0, ay1, ax1)]
        if max(by0, bx0, by1, bx1) <= 1.5:
            by0, bx0, by1, bx1 = [x * 1000 for x in (by0, bx0, by1, bx1)]
        iy0 = max(min(ay0, ay1), min(by0, by1)); iy1 = min(max(ay0, ay1), max(by0, by1))
        ix0 = max(min(ax0, ax1), min(bx0, bx1)); ix1 = min(max(ax0, ax1), max(bx0, bx1))
        inter = max(0.0, iy1 - iy0) * max(0.0, ix1 - ix0)
        aa = abs(ay1 - ay0) * abs(ax1 - ax0); bb = abs(by1 - by0) * abs(bx1 - bx0)
        return inter / (aa + bb - inter) if aa + bb - inter > 0 else 0.0
    except Exception:
        return 0.0


def bbox_direction_tags(bbox):
    g = C._bbox_to_grid(bbox)
    if g is None or not g.any():
        return []
    n = int(g.sum())
    tags = []
    for term in sorted(C.MAPPED_DIRECTIONS):
        dg = C.direction_grid_for_term(term)
        if dg is None:
            continue
        cont = float((dg & g).sum()) / n
        if cont >= 0.6:
            tags.append(term)
    return tags


def numeric_values(text):
    vals = []
    for m in NUM_DEC_RX.finditer(text or ""):
        raw = m.group(0)
        try:
            body = raw[:-1] if raw.endswith("%") else raw
            mant = body
            exp = 0
            if "e" in body.lower():
                mant, es = re.split(r"[eE]", body)
                exp = int(es)
            mant_dec = len(mant.split(".")[1]) if "." in mant else 0
            if raw.endswith("%"):
                v = float(body) / 100.0
                dec = mant_dec - exp + 2
            else:
                v = float(body)
                dec = mant_dec - exp
            dec = max(0, min(12, dec))
            vals.append({"raw": raw, "value": v, "decimals": dec, "start": m.start(), "end": m.end()})
        except Exception:
            pass
    return vals


def value_matches(v, known, decimals=None, rel=True):
    for k in known:
        if decimals is not None:
            tol = 0.5 * (10 ** (-decimals)) + 1e-7
            if abs(v - k) <= tol:
                return True
        elif rel:
            if abs(v - k) <= max(0.005, 0.01 * abs(k)):
                return True
    return False


def set_match(v, values, tol=0.005):
    return any(abs(v - x) <= tol for x in values)


def set_lost_new(prev, nxt, tol=0.005):
    lost = [v for v in prev if not set_match(v, nxt, tol)]
    new = [v for v in nxt if not set_match(v, prev, tol)]
    return lost, new


def extract_tool_claims(text):
    """Return claimed measured / claimed unmeasured tool sets (clause-local)."""
    claimed_measured = set(); claimed_unmeasured = set()
    sents = C.split_sentences(text or "")
    unmeas_rx = re.compile(r"(?i)未被?调用|未调用|尚未调用|未测量|未被测量|尚未测量|没有被?调用|未使用|未执行|"
                           r"无需(?:再)?(?:调用|测量|补测)|不需要(?:再)?(?:调用|测量|补测)|无需补测|没有调用|未进行|"
                           r"not\s+call(?:ed)?|not\s+measur|unmeasured|was\s+not\s+(?:called|measured)")
    meas_value_rx = re.compile(r"(?:分数|得分|响应|可靠性|候选|热图|峰值|异常分数|图级分数)[^。；，,]{0,18}?[-+]?\d|"
                               r"(?:给出|返回|测得|检测到|输出|报告|显示)[^。；，,]{0,16}(?:分数|响应|可靠性|候选|结果|异常|热点|局部)|"
                               r"\b(?:score|response|reliability|candidate|confidence)\b[^.;\n]{0,18}?[-+]?\d", re.I)
    for sent in sents:
        clauses = re.split(r"[，,；;]|(?=\b(?:but|however|while)\b)|(?=但是|不过|但(?![是]))", sent)
        for cl in clauses:
            cl = (cl or "").strip()
            if not cl:
                continue
            mentions = {tool: list(rx.finditer(cl)) for tool, rx in TOOL_RX.items() if rx.search(cl)}
            if not mentions:
                continue
            um = unmeas_rx.search(cl)
            if um:
                assigned = []
                for tool, ms in mentions.items():
                    dist = min((0 if not (m.end() <= um.start() or m.start() >= um.end())
                                else min(abs(m.start() - um.end()), abs(um.start() - m.end())))
                               for m in ms)
                    if dist <= 12:
                        assigned.append((dist, tool))
                if assigned:
                    for _, tool in assigned:
                        claimed_unmeasured.add(tool)
                else:
                    nearest = min((min(abs(m.start() - um.end()), abs(um.start() - m.end())), tool)
                                  for tool, ms in mentions.items() for m in ms)
                    claimed_unmeasured.add(nearest[1])
                continue
            if re.search(r"应调用|可调用|可以考虑(?:调用|使用)|建议(?:调用|使用)|下一步|如需|若需", cl) and not re.search(r"\d\.\d", cl):
                continue
            if meas_value_rx.search(cl):
                for tool in mentions:
                    claimed_measured.add(tool)
    return claimed_measured, claimed_unmeasured, sents


def positive_strong_claim(text):
    """Rule proxy: a non-negated clause explicitly claims strong/high-reliability evidence."""
    rx = re.compile(r"强候选|强证据|确凿|有力证据|明确证据|充分证据|强支持|strong\s+candidate|strong\s+evidence|高可靠性(?:的)?(?:证据|支持)|高可靠性[^。；，,]{0,6}(?:证据|支持)", re.I)
    found = []
    for sent in C.split_sentences(text or ""):
        for cl in re.split(r"[，,；;]|(?=\b(?:but|however|while)\b)|(?=但是|不过|但(?![是]))", sent):
            cl = (cl or "").strip()
            if not cl: continue
            m = rx.search(cl)
            if not m: continue
            pre = cl[:m.start()]
            if re.search(r"[未不无没非]|缺乏|不足|排除|无需|不能|无法", pre):
                continue
            if re.search(r"(?:标准|门槛|阈值|程度|级别|水平|要求|可靠性图|色标|图例|显示为|红色|黄色|绿色|蓝色)", cl):
                continue
            # exclude "可靠性较高/很高" when explicitly saying no strong candidate? still a positive claim
            found.append(cl[:180])
    return found


def known_tool_values(rec, ev_audit, chain, metadata):
    known = {"probe": set(), "trufor": set(), "pim": set(), "all": set()}
    def add(tool, vals):
        for v in vals:
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)):
                fv = float(v)
                if abs(fv) <= 100.0:
                    known.setdefault(tool, set()).add(fv)
                    known["all"].add(fv)
    add("probe", [rec.get("probe_score"), ev_audit.get("probe_score")])
    add("trufor", [rec.get("trufor_score"), ev_audit.get("local_candidate_max_mean"),
                   ev_audit.get("trufor_candidate_max_mean"), ev_audit.get("trufor_candidate_min_reliability")])
    for c in ev_audit.get("candidates") or []:
        if not isinstance(c, dict):
            continue
        for src, ps in (c.get("per_source") or {}).items():
            if isinstance(ps, dict):
                tool = str(src).lower()
                add(tool, [ps.get("mean_response"), ps.get("reliability"), ps.get("area_fraction")])
        for src in (c.get("sources") or []):
            pass
    for tok in chain or []:
        if not isinstance(tok, dict):
            continue
        source = str(tok.get("source") or "")
        tool = "probe" if "probe" in source else ("trufor" if "trufor" in source else ("pim" if "pim" in source else source.lower()))
        add(tool, [tok.get("raw_metric"), tok.get("strength"), tok.get("reliability")])
        ms = tok.get("map_stats") or {}
        if isinstance(ms, dict):
            add(tool, [ms.get("anomaly_peak"), ms.get("high_response_fraction"),
                       ms.get("confidence_mean"), ms.get("low_confidence_fraction")])
        for cr in tok.get("candidate_regions") or []:
            if isinstance(cr, dict):
                add(tool, [cr.get("mean_response"), cr.get("reliability"), cr.get("area_fraction"),
                           cr.get("rank_score")])
                bb = cr.get("bbox_normalized_1000")
                if isinstance(bb, list) and len(bb) == 4:
                    add(tool, [abs(float(bb[2]) - float(bb[0])) * abs(float(bb[3]) - float(bb[1])) / 1e6])
        for key in ("high_response_bbox_1000", "high_response_fraction"):
            if isinstance(tok.get(key), (int, float)):
                add(tool, [tok.get(key)])
        # spatial relation numeric facts attached to delivered tokens
        for key, val in tok.items():
            if isinstance(val, dict) and ("spatial" in key.lower() or "relation" in key.lower()):
                for vv in val.values():
                    if isinstance(vv, (int, float)): add(tool, [vv])
            if isinstance(val, list) and ("spatial" in key.lower() or "relation" in key.lower()):
                for item in val:
                    if isinstance(item, dict):
                        for vv in item.values():
                            if isinstance(vv, (int, float)): add(tool, [vv])
    # candidate spatial relation values from evidence_audit
    for c in ev_audit.get("candidates") or []:
        if isinstance(c, dict):
            for sr in c.get("spatial_relations") or []:
                if isinstance(sr, dict):
                    vals = [v for v in sr.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
                    if vals:
                        for tool in ("probe", "trufor", "pim"):
                            add(tool, vals)
            bb = c.get("bbox_normalized_1000")
            if isinstance(bb, list) and len(bb) == 4:
                for tool in ("probe", "trufor", "pim"):
                    add(tool, [abs(float(bb[2]) - float(bb[0])) * abs(float(bb[3]) - float(bb[1])) / 1e6])
    return known


def audit_numeric_citations(field_text, known, threshold_cues=True):
    """Tool-attributed decimal/percent citations; return counts & unsupported examples."""
    out = {"citations_n": 0, "supported_n": 0, "threshold_supported_n": 0,
           "unsupported_n": 0, "unsupported_examples": [], "by_tool": {}}
    sents = C.split_sentences(field_text or "")
    for s in sents:
        mentions = []
        for tool, rx in TOOL_RX.items():
            for m in rx.finditer(s):
                mentions.append((m.start(), m.end(), tool))
        if not mentions:
            continue
        # split into tool-local clauses by nearest tool mention
        for nv in numeric_values(s):
            pos = nv["start"]
            # nearest tool mention by character distance
            nearest = min(mentions, key=lambda x: (0 if x[0] <= pos <= x[1] + 140 else 10) + min(abs(pos - x[0]), abs(pos - x[1])))
            dist = min(abs(pos - nearest[0]), abs(pos - nearest[1]))
            if dist > 140:
                continue
            tool = nearest[2]
            # avoid numbers inside URLs/IDs
            if re.search(r"[A-Za-z_]$", s[max(0, pos - 1):pos] if pos > 0 else ""):
                continue
            v = nv["value"]
            # evidence_type rules thresholds sometimes written "0.5以上"
            ctx = s[max(0, pos - 30):min(len(s), nv["end"] + 30)]
            thresh = bool(re.search(r"阈值|标准|门槛|以上|低于|高于|≥|>=|>|<|不超过|达到|超过|位于|区间|档|范围|\[", ctx))
            ok = value_matches(v, known.get(tool, set()), decimals=nv["decimals"])
            if not ok:
                # allow cited values matching any known expert value of same tool cluster (e.g. PIM citing TruFor overlap/area)
                ok = value_matches(v, known.get("all", set()), decimals=nv["decimals"])
            th_ok = bool(thresh and (value_matches(v, THRESHOLD_VALS, decimals=nv["decimals"]) or value_matches(v, {0.0, 0.2, 0.4, 0.6, 0.8, 1.0}, decimals=nv["decimals"])) or (bool(re.search(r"位于|区间|档|范围|\[", ctx)) and value_matches(v, {0.0, 0.2, 0.4, 0.6, 0.8, 1.0}, decimals=nv["decimals"])))
            out["citations_n"] += 1
            bt = out["by_tool"].setdefault(tool, {"citations_n": 0, "supported_n": 0, "threshold_supported_n": 0, "unsupported_n": 0})
            bt["citations_n"] += 1
            if ok:
                out["supported_n"] += 1; bt["supported_n"] += 1
            elif th_ok:
                out["threshold_supported_n"] += 1; bt["threshold_supported_n"] += 1
            else:
                out["unsupported_n"] += 1; bt["unsupported_n"] += 1
                if len(out["unsupported_examples"]) < 5:
                    out["unsupported_examples"].append({"tool": tool, "number": nv["raw"], "value": v,
                                                        "sentence": s[:240]})
    return out


def main():
    C.ensure_dirs()
    truth = C.load_truth()
    inputs = C.load_inputs()
    sids = [r["sample_id"] for r in inputs]
    g_recs = C.load_g_records(with_trace=False)
    # existing expert adoption audit (read-only)
    adopt = {}
    p = C.FORMAL / "analysis" / "expert_adoption_analysis.csv"
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            if r.get("group") == "G_auto_deep":
                adopt[r["sample_id"]] = r
    print(f"[g-evidence] sids={len(sids)}", flush=True)

    rows = []
    rows_detail = []
    for k, sid in enumerate(sids):
        rec = g_recs.get(sid) or {}
        trace = {}
        tp = rec.get("trace_path")
        if tp:
            pp = Path(tp) if Path(tp).is_absolute() else ROOT / tp
            trace = C.jload(pp, {}) or {}
        t = truth[sid]
        try:
            pj = project_prediction(rec, trace) if rec else {}
        except Exception:
            pj = {}
        formal_overall = pj.get("valid_overall")
        formal_local = pj.get("valid_local")
        valid_regions = pj.get("valid_regions") or []
        ev_audit = rec.get("evidence_audit") if isinstance(rec.get("evidence_audit"), dict) else {}
        spatial = rec.get("spatial_evidence_audit") if isinstance(rec.get("spatial_evidence_audit"), dict) else {}
        cad = rec.get("candidate_adoption_audit_summary") if isinstance(rec.get("candidate_adoption_audit_summary"), dict) else {}
        chain = trace.get("evidence_chain") or []
        metadata = trace.get("metadata") or {}
        token_by_id = {str(e.get("evidence_id")): e for e in chain if isinstance(e, dict) and e.get("evidence_id")}
        def token_tool(tok):
            src = str(tok.get("source") or "")
            if "probe" in src: return "probe"
            if "trufor" in src: return "trufor"
            if "pim" in src: return "pim"
            return src
        chain_tools = set(token_tool(e) for e in chain if isinstance(e, dict))
        order = list(rec.get("executed_order") or [])
        order_set = set(str(x) for x in order)
        flags = {"probe": bool(ev_audit.get("probe_measured")), "trufor": bool(ev_audit.get("trufor_measured")),
                 "pim": bool(ev_audit.get("pim_measured"))}
        flag_set = {k for k, v in flags.items() if v}
        order_eq_flags = order_set == flag_set
        chain_eq_order = chain_tools == order_set
        measured = flag_set | order_set
        # Ledger findings
        ledger_by_field = {}
        ledger_kinds = collections.Counter()
        ledger_sev = collections.Counter()
        ledger_examples = []
        try:
            served = metadata.get("available_experts") or []
            tb = metadata.get("tool_bindings") or {}
            names = {v["expert"]: k for k, v in tb.items() if isinstance(v, dict) and "expert" in v}
            sys_texts = [m.get("value", "") for m in trace.get("conversations") or []
                         if m.get("from") == "user" and str(m.get("value", "")).startswith("[System:")]
            led = Ledger.from_session(chain, skipped_sources=[], served=served, system_texts=sys_texts,
                                      tool_names=names, strict_local_aliases=False)
            for field in ("synthesis", "report", "reasoning"):
                txt = rec.get(field) or ""
                fs = led.findings(txt) if txt else []
                ledger_by_field[field] = len(fs)
                if fs and len(ledger_examples) < 8:
                    for x in fs[:2]:
                        ledger_examples.append({"field": field, "kind": x.get("kind"),
                                                "severity": x.get("severity"),
                                                "why": str(x.get("why") or "")[:220],
                                                "sentence": str(x.get("sentence") or "")[:200]})
                for x in fs:
                    ledger_kinds[str(x.get("kind"))] += 1
                    ledger_sev[str(x.get("severity"))] += 1
        except Exception as exc:
            ledger_by_field["error"] = f"{type(exc).__name__}: {exc}"
        # tool claims per field / combined
        claims = {}
        for field in ("synthesis", "report", "reasoning"):
            txt = rec.get(field) or ""
            cm, cu, sents = extract_tool_claims(txt)
            claims[field] = {"claimed_measured": sorted(cm), "claimed_unmeasured": sorted(cu),
                             "unmeasured_written_as_measured": sorted(cm - measured),
                             "measured_written_as_unmeasured": sorted(cu & measured)}
        union_claimed_measured = set(x for f in claims.values() for x in f["claimed_measured"])
        union_claimed_unmeasured = set(x for f in claims.values() for x in f["claimed_unmeasured"])
        unmeasured_as_measured = sorted(union_claimed_measured - measured)
        measured_as_unmeasured = sorted(union_claimed_unmeasured & measured)
        # evidence / candidate ids / bboxes per field
        id_stats = {}
        for field in ("synthesis", "report", "reasoning"):
            txt = rec.get(field) or ""
            eids = list(dict.fromkeys(EID_RX.findall(txt)))
            cids = list(dict.fromkeys(CID_RX.findall(txt)))
            bboxes = [list(map(int, m.groups())) for m in BBOX_RX.finditer(txt)]
            cand_ids = {str(c.get("candidate_id")) for c in ev_audit.get("candidates") or [] if isinstance(c, dict)}
            cand_boxes = [c.get("bbox_normalized_1000") for c in ev_audit.get("candidates") or []
                          if isinstance(c, dict) and isinstance(c.get("bbox_normalized_1000"), list)]
            bbox_matched = 0; bbox_unmatched = []
            for b in bboxes:
                if any(bbox_iou_norm(b, cb) >= 0.999 for cb in cand_boxes):
                    bbox_matched += 1
                else:
                    if len(bbox_unmatched) < 3:
                        bbox_unmatched.append(b)
            id_stats[field] = {
                "evidence_ids_cited_n": len(eids),
                "evidence_ids_missing_n": sum(1 for x in eids if x not in token_by_id),
                "evidence_ids_missing": [x for x in eids if x not in token_by_id][:5],
                "candidate_ids_cited_n": len(cids),
                "candidate_ids_missing_n": sum(1 for x in cids if x not in cand_ids),
                "candidate_ids_missing": [x for x in cids if x not in cand_ids][:5],
                "bbox_refs_n": len(bboxes), "bbox_refs_exact_candidate_n": bbox_matched,
                "bbox_refs_unmatched_n": len(bboxes) - bbox_matched,
                "bbox_refs_unmatched_examples": bbox_unmatched,
            }
        # numeric citation audit
        known = known_tool_values(rec, ev_audit, chain, metadata)
        num_stats = {}
        for field in ("synthesis", "report", "reasoning"):
            num_stats[field] = audit_numeric_citations(rec.get(field) or "", known)
        # final accepted region provenance
        candidate_by_id = {}
        ev_candidates = ev_audit.get("candidates") or []
        # augment with trace candidate_regions areas/values keyed by id
        trace_cands = {}
        for tok in chain:
            if isinstance(tok, dict):
                for cr in tok.get("candidate_regions") or []:
                    if isinstance(cr, dict) and cr.get("candidate_id"):
                        trace_cands.setdefault(str(cr["candidate_id"]), cr)
        for c in ev_candidates:
            if isinstance(c, dict) and c.get("candidate_id"):
                cid = str(c["candidate_id"])
                tc = trace_cands.get(cid) or {}
                vals = set()
                for src, ps in (c.get("per_source") or {}).items():
                    if isinstance(ps, dict):
                        for v in (ps.get("mean_response"), ps.get("reliability"), ps.get("area_fraction")):
                            if isinstance(v, (int, float)): vals.add(float(v))
                for v in (tc.get("mean_response"), tc.get("reliability"), tc.get("area_fraction")):
                    if isinstance(v, (int, float)): vals.add(float(v))
                cb = c.get("bbox_normalized_1000")
                if isinstance(cb, list) and len(cb) == 4:
                    vals.add(abs(float(cb[2]) - float(cb[0])) * abs(float(cb[3]) - float(cb[1])) / 1e6)
                for sr in c.get("spatial_relations") or []:
                    if isinstance(sr, dict):
                        for v in sr.values():
                            if isinstance(v, (int, float)) and not isinstance(v, bool): vals.add(float(v))
                candidate_by_id[cid] = {"candidate": c, "trace": tc, "known_values": vals}
        region_audits = []
        total_region_n = 0; region_exact_n = 0; region_match_n = 0
        region_ev_missing = 0; region_source_mismatch = 0; region_num_unsupported = 0
        for ri, reg in enumerate(valid_regions or []):
            if not isinstance(reg, dict):
                continue
            total_region_n += 1
            bbox = reg.get("bbox") or reg.get("bbox_normalized_1000") or reg.get("bbox_norm")
            best = None; best_iou = -1.0
            for cid, cm in candidate_by_id.items():
                cb = cm["candidate"].get("bbox_normalized_1000") or cm["trace"].get("bbox_normalized_1000")
                iou = bbox_iou_norm(bbox, cb) if (bbox and cb) else 0.0
                if iou > best_iou:
                    best_iou = iou; best = cid
            exact = bool(best is not None and best_iou >= 0.999)
            matched = bool(best is not None and best_iou >= 0.9)
            if exact: region_exact_n += 1
            if matched: region_match_n += 1
            reason = str(reg.get("reason") or "")
            evids = list(reg.get("evidence") or [])
            missing_ev = [e for e in evids if e not in token_by_id]
            if missing_ev: region_ev_missing += 1
            cand_sources = set()
            if best and best in candidate_by_id:
                cand_sources = set(str(x) for x in (candidate_by_id[best]["candidate"].get("sources") or []))
            source_mismatch = []
            for e in evids:
                tok = token_by_id.get(e)
                if tok:
                    tt = token_tool(tok)
                    if cand_sources and tt not in cand_sources:
                        source_mismatch.append({"evidence_id": e, "tool": tt, "candidate_sources": sorted(cand_sources)})
            if source_mismatch: region_source_mismatch += 1
            reason_vals = numeric_values(reason)
            reason_known = set(candidate_by_id[best]["known_values"]) if best in candidate_by_id else set()
            reason_known |= set(known.get("all", set()))
            reason_unsupported = []
            if reason_vals:
                for nv in reason_vals:
                    if not value_matches(nv["value"], reason_known, decimals=nv["decimals"]):
                        if not (value_matches(nv["value"], THRESHOLD_VALS, decimals=nv["decimals"]) and
                                re.search(r"阈|标准|≥|>=", reason)):
                            reason_unsupported.append(nv["raw"])
            if reason_unsupported: region_num_unsupported += 1
            region_audits.append({
                "region_index": ri, "bbox": bbox, "scope": reg.get("scope"),
                "best_candidate_id": best, "best_bbox_iou": round(best_iou, 4) if best is not None else None,
                "exact_candidate_match": exact, "near_candidate_match_ge_0.9": matched,
                "candidate_sources": sorted(cand_sources), "region_evidence_ids": evids,
                "missing_evidence_ids": missing_ev, "source_mismatch": source_mismatch,
                "reason": reason, "reason_chars": len(reason),
                "reason_numeric_vals_n": len(reason_vals),
                "reason_numeric_unsupported_n": len(reason_unsupported),
                "reason_numeric_unsupported": reason_unsupported,
                "reason_directions": C.extract_directions(reason)[0],
                "reason_objects": [o["term"] for o in C.extract_objects(reason)][:6],
            })
        # directions in fields vs final regions
        field_dirs = {f: C.extract_directions(rec.get(f) or "")[0] for f in ("synthesis", "report", "reasoning")}
        final_region_tags = []
        for reg in valid_regions or []:
            if isinstance(reg, dict):
                b = reg.get("bbox") or reg.get("bbox_normalized_1000")
                if b: final_region_tags.extend(bbox_direction_tags(b))
        final_region_tags = sorted(set(final_region_tags))
        syn_dirs_mapped = [x for x in field_dirs["synthesis"] if x in C.MAPPED_DIRECTIONS]
        dir_overlap = sorted(set(syn_dirs_mapped) & set(final_region_tags))
        dir_disjoint = bool(syn_dirs_mapped and final_region_tags and not dir_overlap)
        # strong/weak evidence audit
        cand_list = [c for c in ev_candidates if isinstance(c, dict)]
        strong_total = sum(1 for c in cand_list if c.get("strong_candidate"))
        multi_source = [c for c in cand_list if len(c.get("sources") or []) > 1]
        multi_source_low_iou = 0
        for c in multi_source:
            ps = c.get("per_source") or {}
            boxes = []
            for src, v in ps.items():
                if isinstance(v, dict):
                    b = v.get("bbox_normalized_1000")
                    if isinstance(b, list) and len(b) == 4:
                        boxes.append(b)
            if len(boxes) > 1:
                min_iou = min(bbox_iou_norm(boxes[0], b2) for b2 in boxes[1:])
                if min_iou < 0.2:
                    multi_source_low_iou += 1
        strong_claim_fields = [f for f in ("synthesis", "report", "reasoning")
                               if positive_strong_claim(rec.get(f) or "")]
        strong_claim_without_strong = bool(strong_claim_fields and strong_total == 0)
        no_strong_but_tampered = bool(formal_local == "Tampered" and strong_total == 0)
        spatial_findings = spatial.get("findings") or []
        finding_codes = collections.Counter(str(fd.get("code")) for fd in spatial_findings if isinstance(fd, dict))
        finding_status = collections.Counter(str(fd.get("audit_status")) for fd in spatial_findings if isinstance(fd, dict))
        existing_adopt = adopt.get(sid) or {}
        # stage transfer
        measured_tools = order_set
        def stage_extract(txt):
            cm, cu, _ = extract_tool_claims(txt)
            eids = list(dict.fromkeys(EID_RX.findall(txt or "")))
            cids = list(dict.fromkeys(CID_RX.findall(txt or "")))
            nvals = [x["value"] for x in numeric_values(txt or "") if 0.0 <= x["value"] <= 1.5]
            dirs = C.extract_directions(txt or "")[0]
            objs = sorted(set(o["term"] for o in C.extract_objects(txt or "")))
            jud = C.parse_explicit_judgment(txt or "", "G")
            loc_j = C.parse_local_judgment(txt or "", "G")
            return {"present": bool(txt), "tools_measured_mentioned": sorted(cm),
                    "tools_unmeasured_mentioned": sorted(cu),
                    "evidence_ids": eids, "candidate_ids": cids, "numeric_vals": nvals,
                    "directions": dirs, "objects": objs,
                    "stated_overall": jud.get("stated_overall_label"),
                    "stated_local": loc_j}
        stages = {f: stage_extract(rec.get(f) or "") for f in ("reasoning", "report", "synthesis")}
        def pair_transfer(a, b):
            sa = stages[a]; sb = stages[b]
            if not (sa["present"] and sb["present"]):
                return {"applicable": False, "reason": "missing_field"}
            ta = set(sa["tools_measured_mentioned"]); tb = set(sb["tools_measured_mentioned"])
            lost_tools = sorted((ta & measured_tools) - (tb | set(sb["tools_unmeasured_mentioned"])))
            new_tools = sorted(tb - ta)
            new_tools_unmeasured = sorted(set(new_tools) - measured_tools)
            eids_lost = [x for x in sa["evidence_ids"] if x not in set(sb["evidence_ids"])]
            eids_new = [x for x in sb["evidence_ids"] if x not in set(sa["evidence_ids"])]
            eids_new_unsupported = [x for x in eids_new if x not in token_by_id]
            cids_lost = [x for x in sa["candidate_ids"] if x not in set(sb["candidate_ids"])]
            cids_new = [x for x in sb["candidate_ids"] if x not in set(sa["candidate_ids"])]
            cids_new_unsupported = [x for x in cids_new if x not in candidate_by_id]
            lost_num, new_num = set_lost_new(sa["numeric_vals"], sb["numeric_vals"], tol=0.005)
            new_num_unsupported = [round(v, 4) for v in new_num
                                   if not value_matches(v, known.get("all", set()), rel=True) and not value_matches(v, THRESHOLD_VALS)]
            da = set(sa["directions"]); db = set(sb["directions"])
            dir_lost = sorted(da - db); dir_new = sorted(db - da)
            overall_a = sa["stated_overall"]; overall_b = sb["stated_overall"]
            local_a = sa["stated_local"]; local_b = sb["stated_local"]
            verdict_contradict = bool(overall_a and overall_b and overall_a != overall_b)
            local_contradict = bool(local_a and local_b and local_a != local_b)
            new_unsupported_n = len(new_tools_unmeasured) + len(eids_new_unsupported) + len(cids_new_unsupported) + len(new_num_unsupported)
            return {"applicable": True, "measured_tools_lost_n": len(lost_tools), "measured_tools_lost": lost_tools,
                    "new_tools_n": len(new_tools), "new_tools_unmeasured_n": len(new_tools_unmeasured),
                    "new_tools_unmeasured": new_tools_unmeasured,
                    "evidence_ids_lost_n": len(eids_lost), "evidence_ids_lost": eids_lost[:8],
                    "evidence_ids_new_n": len(eids_new), "evidence_ids_new_unsupported_n": len(eids_new_unsupported),
                    "candidate_ids_lost_n": len(cids_lost), "candidate_ids_lost": cids_lost[:8],
                    "candidate_ids_new_n": len(cids_new), "candidate_ids_new_unsupported_n": len(cids_new_unsupported),
                    "numeric_lost_n": len(lost_num), "numeric_lost_examples": [round(x, 4) for x in lost_num[:8]],
                    "numeric_new_n": len(new_num), "numeric_new_unsupported_n": len(new_num_unsupported),
                    "numeric_new_unsupported_examples": new_num_unsupported[:8],
                    "directions_lost_n": len(dir_lost), "directions_new_n": len(dir_new),
                    "direction_changed": bool(dir_lost or dir_new),
                    "stated_overall_a": overall_a, "stated_overall_b": overall_b,
                    "stated_local_a": local_a, "stated_local_b": local_b,
                    "verdict_contradiction": verdict_contradict, "local_contradiction": local_contradict,
                    "new_unsupported_fact_n": new_unsupported_n}
        transfers = {f"{a}_to_{b}": pair_transfer(a, b)
                     for a, b in (("reasoning", "report"), ("report", "synthesis"), ("reasoning", "synthesis"))}
        # stage explicit verdict vs formal
        stage_vs_final = {f: {"stated_overall": stages[f]["stated_overall"],
                              "matches_formal_overall": (stages[f]["stated_overall"] == formal_overall) if stages[f]["stated_overall"] else None}
                          for f in ("reasoning", "report", "synthesis")}
        # summary row
        row = {
            "sample_id": sid, "truth_group": t["truth_group"], "dataset": t["dataset"],
            "truth_overall": t["truth_overall"], "truth_local": t["truth_local"],
            "formal_overall": formal_overall, "formal_local": formal_local,
            "synthesis_present": bool(rec.get("synthesis")),
            "report_present": bool(rec.get("report")), "reasoning_present": bool(rec.get("reasoning")),
            "expert_calls_record": rec.get("expert_calls"),
            "executed_order": order, "measured_tools": sorted(measured),
            "order_eq_audit_flags": order_eq_flags, "chain_eq_order": chain_eq_order,
            "evidence_chain_tools": sorted(chain_tools),
            "chain_evidence_n": len(chain), "evidence_audit_evidence_ids_n": len(ev_audit.get("evidence_ids") or []),
            "evidence_audit_candidates_n": len(ev_candidates),
            "strong_candidate_total_n": strong_total,
            "has_strong_candidate": bool(strong_total > 0),
            "candidate_adoption_summary": {k: cad.get(k) for k in (
                "candidate_count", "strong_candidate_count", "strong_candidates_adopted_as_tampered",
                "strong_candidates_not_adopted", "strong_not_adopted_not_discussed",
                "strong_not_adopted_specific_rule_hit", "strong_not_adopted_exclusion_basis_only",
                "strong_not_adopted_other_reference", "final_local_tampered",
                "no_strong_candidate_but_final_tampered", "final_tampered_without_cited_strong_candidate")},
            "strong_claim_without_strong_candidate": strong_claim_without_strong,
            "strong_claim_fields": strong_claim_fields,
            "no_strong_candidate_but_final_tampered_independent": no_strong_but_tampered,
            "existing_weak_evidence_over_adoption": existing_adopt.get("weak_evidence_over_adoption") in ("True", "true", True),
            "existing_visual_expert_conflict": existing_adopt.get("visual_expert_conflict") in ("True", "true", True),
            "existing_strong_hit_not_adopted": existing_adopt.get("strong_hit_not_adopted") in ("True", "true", True),
            "existing_strong_fp_wrongly_adopted": existing_adopt.get("strong_fp_wrongly_adopted") in ("True", "true", True),
            "existing_reasonable_abstention": existing_adopt.get("reasonable_abstention") in ("True", "true", True),
            "multi_source_candidates_n": len(multi_source),
            "multi_source_low_overlap_merged_n": multi_source_low_iou,
            "spatial_findings_n": len(spatial_findings),
            "spatial_finding_codes": dict(finding_codes),
            "spatial_finding_status": dict(finding_status),
            "ledger_findings_total_n": sum(ledger_kinds.values()),
            "ledger_defect_n": ledger_sev.get("defect", 0),
            "ledger_candidate_n": ledger_sev.get("candidate", 0),
            "ledger_findings_by_field": ledger_by_field,
            "ledger_kinds": dict(ledger_kinds),
            "ledger_examples": ledger_examples[:3],
            "tool_claims": claims,
            "unmeasured_written_as_measured_n_tools": len(unmeasured_as_measured),
            "unmeasured_written_as_measured_tools": unmeasured_as_measured,
            "measured_written_as_unmeasured_n_tools": len(measured_as_unmeasured),
            "measured_written_as_unmeasured_tools": measured_as_unmeasured,
            "id_and_bbox_audit": id_stats,
            "numeric_citation_audit": num_stats,
            "accepted_regions_n": total_region_n,
            "accepted_region_candidate_exact_n": region_exact_n,
            "accepted_region_candidate_near_ge_0.9_n": region_match_n,
            "accepted_region_evidence_missing_n": region_ev_missing,
            "accepted_region_source_mismatch_n": region_source_mismatch,
            "accepted_region_reason_numeric_unsupported_n": region_num_unsupported,
            "accepted_region_audits": region_audits,
            "field_directions": field_dirs,
            "final_region_direction_tags": final_region_tags,
            "synthesis_final_region_direction_overlap": dir_overlap,
            "synthesis_final_region_direction_disjoint": dir_disjoint,
            "stage_transfer": transfers,
            "stage_verdict_vs_final": stage_vs_final,
            "trace_ground_truth_none": trace.get("ground_truth") is None,
        }
        rows.append(row)
        if ledger_examples or (unmeasured_as_measured or measured_as_unmeasured) or strong_claim_without_strong or \
                (region_ev_missing or region_source_mismatch or region_num_unsupported) or dir_disjoint:
            rows_detail.append(row)
        if (k + 1) % 250 == 0:
            print(f"  G evidence {k+1}/{len(sids)}", flush=True)

    # aggregate summary
    n = len(rows)
    def cnt(pred):
        return sum(1 for r in rows if pred(r))
    def rt(pred, denom=None):
        return C.rate(cnt(pred), denom if denom is not None else n)
    ledger_kinds_all = collections.Counter()
    ledger_by_field_all = collections.Counter()
    spatial_codes_all = collections.Counter()
    for r in rows:
        ledger_kinds_all.update(r["ledger_kinds"])
        for f, v in r["ledger_findings_by_field"].items():
            if isinstance(v, int): ledger_by_field_all[f] += v
        spatial_codes_all.update(r["spatial_finding_codes"])
    # transfer aggregates
    transfer_summary = {}
    for pair in ("reasoning_to_report", "report_to_synthesis", "reasoning_to_synthesis"):
        vals = [r["stage_transfer"][pair] for r in rows if r["stage_transfer"][pair].get("applicable")]
        nn = len(vals)
        def csum(k):
            return sum(v.get(k, 0) for v in vals if isinstance(v.get(k), (int, float)))
        transfer_summary[pair] = {
            "n_applicable": nn, "n_not_applicable": n - nn,
            "samples_measured_tools_lost_n": sum(1 for v in vals if v.get("measured_tools_lost_n", 0) > 0),
            "measured_tools_lost_total": csum("measured_tools_lost_n"),
            "samples_new_tools_n": sum(1 for v in vals if v.get("new_tools_n", 0) > 0),
            "samples_new_tools_unmeasured_n": sum(1 for v in vals if v.get("new_tools_unmeasured_n", 0) > 0),
            "samples_evidence_ids_lost_n": sum(1 for v in vals if v.get("evidence_ids_lost_n", 0) > 0),
            "samples_evidence_ids_new_n": sum(1 for v in vals if v.get("evidence_ids_new_n", 0) > 0),
            "samples_evidence_ids_new_unsupported_n": sum(1 for v in vals if v.get("evidence_ids_new_unsupported_n", 0) > 0),
            "samples_candidate_ids_lost_n": sum(1 for v in vals if v.get("candidate_ids_lost_n", 0) > 0),
            "samples_candidate_ids_new_unsupported_n": sum(1 for v in vals if v.get("candidate_ids_new_unsupported_n", 0) > 0),
            "samples_numeric_lost_n": sum(1 for v in vals if v.get("numeric_lost_n", 0) > 0),
            "samples_numeric_new_n": sum(1 for v in vals if v.get("numeric_new_n", 0) > 0),
            "samples_numeric_new_unsupported_n": sum(1 for v in vals if v.get("numeric_new_unsupported_n", 0) > 0),
            "samples_direction_changed_n": sum(1 for v in vals if v.get("direction_changed")),
            "samples_verdict_contradiction_n": sum(1 for v in vals if v.get("verdict_contradiction")),
            "samples_local_contradiction_n": sum(1 for v in vals if v.get("local_contradiction")),
            "samples_new_unsupported_fact_n": sum(1 for v in vals if v.get("new_unsupported_fact_n", 0) > 0),
            "total_new_unsupported_facts": csum("new_unsupported_fact_n"),
            "rates": {
                "measured_tools_lost_sample_rate": C.rate(sum(1 for v in vals if v.get("measured_tools_lost_n", 0) > 0), nn),
                "evidence_ids_lost_sample_rate": C.rate(sum(1 for v in vals if v.get("evidence_ids_lost_n", 0) > 0), nn),
                "numeric_lost_sample_rate": C.rate(sum(1 for v in vals if v.get("numeric_lost_n", 0) > 0), nn),
                "direction_changed_sample_rate": C.rate(sum(1 for v in vals if v.get("direction_changed")), nn),
                "new_unsupported_fact_sample_rate": C.rate(sum(1 for v in vals if v.get("new_unsupported_fact_n", 0) > 0), nn),
            },
        }
    # numeric citation totals
    num_tot = {"citations_n": 0, "supported_n": 0, "threshold_supported_n": 0, "unsupported_n": 0}
    num_by_field = {}
    num_by_tool = {}
    for r in rows:
        for f, ns in r["numeric_citation_audit"].items():
            if not isinstance(ns, dict): continue
            for k in num_tot:
                num_tot[k] += ns.get(k, 0)
            fb = num_by_field.setdefault(f, {k: 0 for k in num_tot})
            for k in num_tot:
                fb[k] += ns.get(k, 0)
            for tool, bt in (ns.get("by_tool") or {}).items():
                tb = num_by_tool.setdefault(tool, {k: 0 for k in num_tot})
                for k in num_tot:
                    tb[k] += bt.get(k, 0)
    id_tot = {f: {"cited": 0, "missing": 0, "cid_cited": 0, "cid_missing": 0, "bbox_refs": 0, "bbox_exact": 0}
              for f in ("synthesis", "report", "reasoning")}
    for r in rows:
        for f in id_tot:
            z = r["id_and_bbox_audit"][f]
            id_tot[f]["cited"] += z["evidence_ids_cited_n"]; id_tot[f]["missing"] += z["evidence_ids_missing_n"]
            id_tot[f]["cid_cited"] += z["candidate_ids_cited_n"]; id_tot[f]["cid_missing"] += z["candidate_ids_missing_n"]
            id_tot[f]["bbox_refs"] += z["bbox_refs_n"]; id_tot[f]["bbox_exact"] += z["bbox_refs_exact_candidate_n"]
    summary = {
        "generated_at": C.ts(), "n": n,
        "sample_flags": {
            "order_eq_audit_flags_n": cnt(lambda r: r["order_eq_audit_flags"]),
            "chain_eq_order_n": cnt(lambda r: r["chain_eq_order"]),
            "order_or_chain_mismatch_n": cnt(lambda r: not r["order_eq_audit_flags"] or not r["chain_eq_order"]),
            "synthesis_present_n": cnt(lambda r: r["synthesis_present"]),
            "report_present_n": cnt(lambda r: r["report_present"]),
            "reasoning_present_n": cnt(lambda r: r["reasoning_present"]),
            "trace_ground_truth_none_n": cnt(lambda r: r["trace_ground_truth_none"]),
            "ledger_findings_samples_n": cnt(lambda r: r["ledger_findings_total_n"] > 0),
            "ledger_defect_samples_n": cnt(lambda r: r["ledger_defect_n"] > 0),
            "unmeasured_written_as_measured_samples_n": cnt(lambda r: r["unmeasured_written_as_measured_n_tools"] > 0),
            "measured_written_as_unmeasured_samples_n": cnt(lambda r: r["measured_written_as_unmeasured_n_tools"] > 0),
            "evidence_id_missing_samples_n": cnt(lambda r: sum(r["id_and_bbox_audit"][f]["evidence_ids_missing_n"] for f in ("synthesis", "report", "reasoning")) > 0),
            "candidate_id_missing_samples_n": cnt(lambda r: sum(r["id_and_bbox_audit"][f]["candidate_ids_missing_n"] for f in ("synthesis", "report", "reasoning")) > 0),
            "numeric_unsupported_citation_samples_n": cnt(lambda r: sum(r["numeric_citation_audit"][f].get("unsupported_n", 0) for f in ("synthesis", "report", "reasoning")) > 0),
            "accepted_region_candidate_exact_samples_n": cnt(lambda r: any(a.get("exact_candidate_match") for a in r["accepted_region_audits"])),
            "accepted_region_evidence_missing_samples_n": cnt(lambda r: r["accepted_region_evidence_missing_n"] > 0),
            "accepted_region_source_mismatch_samples_n": cnt(lambda r: r["accepted_region_source_mismatch_n"] > 0),
            "accepted_region_reason_numeric_unsupported_samples_n": cnt(lambda r: r["accepted_region_reason_numeric_unsupported_n"] > 0),
            "accepted_region_samples_n": cnt(lambda r: r["accepted_regions_n"] > 0),
            "synthesis_final_region_direction_disjoint_samples_n": cnt(lambda r: r["synthesis_final_region_direction_disjoint"]),
            "strong_claim_without_strong_candidate_samples_n": cnt(lambda r: r["strong_claim_without_strong_candidate"]),
            "no_strong_candidate_but_final_tampered_independent_n": cnt(lambda r: r["no_strong_candidate_but_final_tampered_independent"]),
            "existing_weak_evidence_over_adoption_samples_n": cnt(lambda r: r["existing_weak_evidence_over_adoption"]),
            "existing_visual_expert_conflict_samples_n": cnt(lambda r: r["existing_visual_expert_conflict"]),
            "existing_strong_hit_not_adopted_samples_n": cnt(lambda r: r["existing_strong_hit_not_adopted"]),
            "existing_strong_fp_wrongly_adopted_samples_n": cnt(lambda r: r["existing_strong_fp_wrongly_adopted"]),
            "existing_reasonable_abstention_samples_n": cnt(lambda r: r["existing_reasonable_abstention"]),
            "multi_source_candidates_samples_n": cnt(lambda r: r["multi_source_candidates_n"] > 0),
            "multi_source_low_overlap_merged_samples_n": cnt(lambda r: r["multi_source_low_overlap_merged_n"] > 0),
            "spatial_findings_samples_n": cnt(lambda r: r["spatial_findings_n"] > 0),
            "has_strong_candidate_samples_n": cnt(lambda r: r["has_strong_candidate"]),
            "final_formal_local_tampered_n": cnt(lambda r: r["formal_local"] == "Tampered"),
            "accepted_regions_total_n": sum(r["accepted_regions_n"] for r in rows),
            "accepted_region_candidate_exact_total_n": sum(r["accepted_region_candidate_exact_n"] for r in rows),
            "accepted_region_candidate_near_ge_0.9_total_n": sum(r["accepted_region_candidate_near_ge_0.9_n"] for r in rows),
        },
        "ledger_finding_kinds": dict(ledger_kinds_all),
        "ledger_findings_by_field": dict(ledger_by_field_all),
        "spatial_finding_codes": dict(spatial_codes_all),
        "numeric_citation_audit_total": num_tot,
        "numeric_citation_audit_by_field": num_by_field,
        "numeric_citation_audit_by_tool": num_by_tool,
        "id_and_bbox_audit_total": id_tot,
        "stage_transfer": transfer_summary,
        "stage_verdict_vs_final_mismatch": {
            f: {
                "n_stated": sum(1 for r in rows if r["stage_verdict_vs_final"][f]["stated_overall"] in ("Real", "Fake", "Uncertain")),
                "mismatch_n": sum(1 for r in rows if r["stage_verdict_vs_final"][f]["matches_formal_overall"] is False),
            } for f in ("reasoning", "report", "synthesis")
        },
        "candidate_adoption_crosscheck": {
            "strong_not_adopted_summary_samples_n": cnt(lambda r: (r["candidate_adoption_summary"].get("strong_candidates_not_adopted") or 0) > 0),
            "no_strong_but_tampered_summary_n": cnt(lambda r: bool(r["candidate_adoption_summary"].get("no_strong_candidate_but_final_tampered"))),
            "final_tampered_without_cited_strong_summary_n": cnt(lambda r: bool(r["candidate_adoption_summary"].get("final_tampered_without_cited_strong_candidate"))),
        },
        "notes": "all metrics are automatic/rule proxies derived from existing outputs; lexical numeric matching is approximate and not human semantic verification; I/J have no comparable expert evidence chain -> N/A",
    }
    # write outputs
    flat_rows = []
    for r in rows:
        fr = {}
        for k, v in r.items():
            if k in ("accepted_region_audits", "stage_transfer", "ledger_examples", "tool_claims"):
                continue
            if isinstance(v, (dict, list)):
                fr[k] = json.dumps(v, ensure_ascii=False)
            else:
                fr[k] = v
        for pair in ("reasoning_to_report", "report_to_synthesis", "reasoning_to_synthesis"):
            tr = r["stage_transfer"][pair]
            fr[f"{pair}_applicable"] = tr.get("applicable")
            for kk in ("measured_tools_lost_n", "evidence_ids_lost_n", "numeric_lost_n", "new_unsupported_fact_n",
                       "direction_changed", "verdict_contradiction", "local_contradiction"):
                fr[f"{pair}_{kk}"] = tr.get(kk)
        flat_rows.append(fr)
    C.wcsv(C.ANALYSIS / "g_evidence_audit_2000.csv", flat_rows)
    C.wcsv(C.AUDIT / "g_evidence_detail_2000.csv", flat_rows)
    C.jwrite(C.AUDIT / "g_evidence_detail_2000.json", {"schema": "g_evidence_audit_14204/1", "generated_at": C.ts(),
                                                       "n": n, "samples": rows})
    C.jwrite(C.ANALYSIS / "g_evidence_summary.json", summary)
    C.wcsv(C.ANALYSIS / "g_evidence_summary.csv",
           [{"metric": k, "value": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
            for k, v in summary["sample_flags"].items()])
    C.jwrite(C.ANALYSIS / "g_stage_transfer_summary.json", transfer_summary)
    C.wcsv(C.ANALYSIS / "g_stage_transfer_summary.csv",
           [{"stage_pair": p, **{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                                 for k, v in vals.items()}} for p, vals in transfer_summary.items()])
    # examples
    ex = collections.defaultdict(list)
    for r in rows:
        if r["ledger_findings_total_n"] and len(ex["ledger_findings"]) < 20:
            for e in r["ledger_examples"][:2]:
                ex["ledger_findings"].append({"sample_id": r["sample_id"], **e})
        if r["unmeasured_written_as_measured_n_tools"] and len(ex["unmeasured_written_as_measured"]) < 20:
            ex["unmeasured_written_as_measured"].append({"sample_id": r["sample_id"],
                                                         "tools": r["unmeasured_written_as_measured_tools"],
                                                         "measured": r["measured_tools"]})
        if r["measured_written_as_unmeasured_n_tools"] and len(ex["measured_written_as_unmeasured"]) < 20:
            ex["measured_written_as_unmeasured"].append({"sample_id": r["sample_id"],
                                                         "tools": r["measured_written_as_unmeasured_tools"],
                                                         "measured": r["measured_tools"]})
        if r["strong_claim_without_strong_candidate"] and len(ex["strong_claim_without_strong"]) < 20:
            ex["strong_claim_without_strong"].append({"sample_id": r["sample_id"],
                                                      "formal_local": r["formal_local"],
                                                      "strong_claim_fields": r["strong_claim_fields"]})
        for r2 in r["accepted_region_audits"]:
            if (r2.get("missing_evidence_ids") or r2.get("source_mismatch") or r2.get("reason_numeric_unsupported_n")) and len(ex["accepted_region_issues"]) < 25:
                ex["accepted_region_issues"].append({"sample_id": r["sample_id"], **{k: r2.get(k) for k in (
                    "region_index", "bbox", "best_candidate_id", "best_bbox_iou", "candidate_sources",
                    "region_evidence_ids", "missing_evidence_ids", "source_mismatch",
                    "reason_numeric_unsupported", "reason")}})
        if r["synthesis_final_region_direction_disjoint"] and len(ex["synthesis_region_direction_disjoint"]) < 20:
            ex["synthesis_region_direction_disjoint"].append({"sample_id": r["sample_id"],
                                                              "synthesis_dirs": r["field_directions"].get("synthesis"),
                                                              "final_region_tags": r["final_region_direction_tags"]})
        for pair in ("reasoning_to_report", "report_to_synthesis"):
            tr = r["stage_transfer"][pair]
            if tr.get("applicable") and tr.get("new_unsupported_fact_n", 0) > 0 and len(ex[f"new_unsupported_{pair}"]) < 15:
                ex[f"new_unsupported_{pair}"].append({"sample_id": r["sample_id"], **{k: tr.get(k) for k in (
                    "new_tools_unmeasured", "evidence_ids_new_unsupported_n", "candidate_ids_new_unsupported_n",
                    "numeric_new_unsupported_n", "numeric_new_unsupported_examples")}})
    C.jwrite(C.AUDIT / "g_evidence_examples.json", {"generated_at": C.ts(), "examples": dict(ex)})
    print(json.dumps({"n": n, "sample_flags": summary["sample_flags"],
                      "ledger_kinds": summary["ledger_finding_kinds"],
                      "numeric": num_tot, "transfer": {k: v.get("rates") for k, v in transfer_summary.items()}},
                     ensure_ascii=False)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
