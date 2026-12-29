#!/usr/bin/env python3
"""§14.203 actual HTTP load check for J workbench page, J mask/overlay refs,
original workbench image/GT refs, and batch001 page."""
from __future__ import annotations
import json, socket, subprocess, sys, time, urllib.request, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    port = free_port()
    root = J.EXP.parent  # sft_data
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1",
                             "--directory", str(root)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []; checks = {}
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(40):
            try:
                urllib.request.urlopen(base + "/", timeout=1).read(10); break
            except Exception:
                time.sleep(0.2)
        def get_url(url, binary=False):
            with urllib.request.urlopen(url, timeout=15) as r:
                b = r.read()
                return r.status, (len(b) if binary else b.decode("utf-8", errors="replace"))
        page_url = base + "/benchmark2000_j_fakeshield_14203/review_j/index.html"
        st, html = get_url(page_url)
        ids = ['f_search','f_dataset','f_module','f_truth_g','f_content','f_era','f_truth_o','f_truth_l',
               'f_j_o','f_j_loc','f_j_route','f_j_dtg','f_h_o','f_g_o','f_f_o','f_flag','f_iou','f_expl',
               'f_pagesize','summary','pager','grid','modal','detail']
        checks["index_html"] = {"status": st, "bytes": len(html), "has_app_js": 'src="app.js"' in html,
                               "has_css": 'href="style.css"' in html,
                               "all_filter_ids": all(f'id="{x}"' in html for x in ids),
                               "has_batch001_link": 'batch001.html' in html}
        if st != 200 or not checks["index_html"]["has_app_js"] or not checks["index_html"]["all_filter_ids"]:
            errors.append("index_load_or_ids_failed")
        for rel, key in [("app.js", "app_js"), ("style.css", "style_css"), ("data/meta.json", "meta_json"),
                         ("data/samples_index.json", "samples_index"), ("batch001.html", "batch001_html"),
                         ("data/batch001_detail.json", "batch001_data")]:
            st2, txt = get_url(urllib.parse.urljoin(page_url, rel))
            checks[key] = {"status": st2, "bytes": len(txt)}
            if st2 != 200 or len(txt) == 0: errors.append(f"fetch_failed:{key}")
        idx = json.loads(urllib.request.urlopen(urllib.parse.urljoin(page_url, "data/samples_index.json"), timeout=15).read().decode())
        checks["samples_index"]["n"] = len(idx)
        if len(idx) != 2000: errors.append(f"index_n={len(idx)}")
        # pick representative flagged samples
        picks = []
        for flag in ("j_false_positive_real", "j_miss_fake_overall", "j_loc_failure", "j_iou_lt_0_1",
                     "j_iou_ge_0_5", "j_expl_any_anomaly", "j_vs_G_disagree", "j_route_mismatch",
                     "j_loc_valid_nonempty_mask"):
            for s in idx:
                if flag in (s.get("flags") or []):
                    picks.append((flag, s["sample_id"])); break
        picks += [("first", idx[0]["sample_id"]), ("last", idx[-1]["sample_id"])]
        seen = set(); sample_checks = []
        for why, sid in picks:
            if (why, sid) in seen: continue
            seen.add((why, sid))
            durl = urllib.parse.urljoin(page_url, f"data/sample/{sid}.json")
            st3, det = get_url(durl)
            d = json.loads(det) if st3 == 200 else {}
            rec = {"why": why, "sample_id": sid, "detail_status": st3,
                   "has_J": bool(d.get("J")), "has_H_I_G_F": all(k in d for k in ("H", "I", "G", "F")),
                   "has_groups10": len(d.get("groups") or {}) == 10,
                   "refs": {}}
            refs = []
            if d.get("J_mask_rel"): refs.append(("J_mask", d["J_mask_rel"]))
            if d.get("J_overlay_rel"): refs.append(("J_overlay", d["J_overlay_rel"]))
            if d.get("gt_mask_rel"): refs.append(("gt_mask", d["gt_mask_rel"]))
            if d.get("gt_overlay_rel"): refs.append(("gt_overlay", d["gt_overlay_rel"]))
            # original image/thumb from old workbench base (validate via path from detail page)
            sid_ = sid
            refs.append(("orig_image", f"../../benchmark2000_formal_14200/review/workbench/assets/images/{sid_}.jpg"))
            refs.append(("orig_thumb", f"../../benchmark2000_formal_14200/review/workbench/assets/thumbs/{sid_}.jpg"))
            for nm, rel in refs:
                try:
                    st4, b4 = get_url(urllib.parse.urljoin(page_url, rel), binary=True)
                    rec["refs"][nm] = {"status": st4, "bytes": b4}
                    if st4 != 200 or b4 <= 0: errors.append(f"ref_failed:{why}:{sid}:{nm}")
                except Exception as exc:
                    rec["refs"][nm] = {"error": str(exc)}; errors.append(f"ref_error:{why}:{sid}:{nm}:{exc}")
            if st3 != 200 or not rec["has_J"] or not rec["has_H_I_G_F"] or not rec["has_groups10"]:
                errors.append(f"detail_failed:{why}:{sid}")
            sample_checks.append(rec)
        checks["sample_http_checks"] = sample_checks
        result = {"schema": "benchmark2000_j_http_validation_14203/1", "generated_at": J.ts(),
                  "server_root": str(root), "port": port, "ok": not errors, "errors": errors,
                  "checks": checks}
    finally:
        try:
            proc.terminate(); proc.wait(timeout=5)
        except Exception:
            try: proc.kill()
            except Exception: pass
    J.jwrite(J.EXP / "workbench_j_http_validation.json", result)
    print(json.dumps({"ok": result["ok"], "errors": errors[:20],
                      "index": checks.get("index_html"), "n_samples": checks.get("samples_index", {}).get("n"),
                      "n_http_samples": len(checks.get("sample_http_checks", []))}, ensure_ascii=False, indent=1))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
