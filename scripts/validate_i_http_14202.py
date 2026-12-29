#!/usr/bin/env python3
"""§14.202 actual HTTP load check for I workbench page & relative image refs."""
from __future__ import annotations
import json, socket, subprocess, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    port = free_port()
    root = I.EXP.parent  # serve sft_data so ../../benchmark2000_formal_14200/... resolves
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
        def get(path, binary=False):
            url = base + path
            with urllib.request.urlopen(url, timeout=10) as r:
                b = r.read()
                return r.status, (len(b) if binary else b.decode("utf-8", errors="replace"))
        page_path = "/benchmark2000_i_fakevlm_14202/review_i/index.html"
        st, html = get(page_path)
        checks["index_html"] = {"status": st, "bytes": len(html), "has_app_js": 'src="app.js"' in html, "has_style": 'href="style.css"' in html,
                               "has_filters": all(f'id="{x}"' in html for x in ["f_search","f_dataset","f_flag","f_i_label","f_i_outcome"])}
        if st != 200 or not checks["index_html"]["has_app_js"]: errors.append("index_load_failed")
        st, app = get("/benchmark2000_i_fakevlm_14202/review_i/app.js")
        checks["app_js"] = {"status": st, "bytes": len(app), "exports": "module.exports" in app, "misclass_label": "i_misclassified_overall" in app}
        st, css = get("/benchmark2000_i_fakevlm_14202/review_i/style.css")
        checks["style_css"] = {"status": st, "bytes": len(css)}
        st, meta = get("/benchmark2000_i_fakevlm_14202/review_i/data/meta.json")
        checks["meta_json"] = {"status": st, "bytes": len(meta)}
        st, idx_txt = get("/benchmark2000_i_fakevlm_14202/review_i/data/samples_index.json")
        idx = json.loads(idx_txt)
        checks["samples_index"] = {"status": st, "n": len(idx)}
        if len(idx) != 2000: errors.append(f"samples_index_n={len(idx)}")
        # pick samples covering flags and first/last
        picks = []
        for flag in ("i_misclassified_overall", "i_truncated_256", "i_parse_disagreement", "i_label_only", "i_abnormal_char"):
            for s in idx:
                if flag in (s.get("flags") or []):
                    picks.append((flag, s["sample_id"])); break
        picks += [("first", idx[0]["sample_id"]), ("last", idx[-1]["sample_id"])]
        seen = set(); sample_checks = []
        for why, sid in picks:
            if (why, sid) in seen: continue
            seen.add((why, sid))
            detail_path = f"/benchmark2000_i_fakevlm_14202/review_i/data/sample/{sid}.json"
            st, det = get(detail_path)
            d = json.loads(det) if st == 200 else {}
            rec = {"why": why, "sample_id": sid, "detail_status": st,
                   "has_I_raw": isinstance((d.get("I_detail") or {}).get("response_official"), str),
                   "has_HFG": all(k in d for k in ("H", "F_fast", "G_auto_deep")),
                   "assets": {}}
            for label, rel in [
                ("thumb", f"/benchmark2000_formal_14200/review/workbench/assets/thumbs/{sid}.jpg"),
                ("image", f"/benchmark2000_formal_14200/review/workbench/assets/images/{sid}.jpg"),
                ("trufor_map", f"/benchmark2000_formal_14200/review/workbench/assets/maps/{sid}__trufor_anomaly.png"),
                ("old_detail", f"/benchmark2000_formal_14200/review/workbench/data/sample/{sid}.json"),
            ]:
                st2, b2 = get(rel, binary=True)
                rec["assets"][label] = {"status": st2, "bytes": b2}
                if st2 != 200 or b2 <= 0: errors.append(f"asset_failed:{why}:{sid}:{label}")
            if st != 200 or not rec["has_I_raw"] or not rec["has_HFG"]:
                errors.append(f"detail_failed:{why}:{sid}")
            sample_checks.append(rec)
        checks["sample_http_checks"] = sample_checks
        result = {"schema": "benchmark2000_i_http_validation_14202/1", "generated_at": I.ts(),
                  "server_root": str(root), "port": port, "ok": not errors,
                  "errors": errors, "checks": checks}
    finally:
        try:
            proc.terminate(); proc.wait(timeout=5)
        except Exception:
            try: proc.kill()
            except Exception: pass
    I.jwrite(I.EXP / "workbench_i_http_validation.json", result)
    print(json.dumps({"ok": result["ok"], "errors": errors[:20],
                      "index": checks.get("index_html"), "n_samples": checks.get("samples_index", {}).get("n"),
                      "n_http_samples": len(checks.get("sample_http_checks", []))}, ensure_ascii=False, indent=1))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
