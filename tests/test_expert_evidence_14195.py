"""§14.195 offline analysis tests (CPU only, no model/expert inference)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M  # noqa: E402
import analyze_expert_evidence_14195 as E  # noqa: E402

OUT = M.OUT


def test_wilson_and_binary_metrics():
    ci = M.wilson_ci(8, 10)
    assert ci["rate"] == 0.8 and 0.4 < ci["lo"] < ci["hi"] < 1.0
    bm = M.binary_metrics([1, 1, 0, 0], [1, 0, 1, 0])
    assert bm["tp"] == 1 and bm["fn"] == 1 and bm["fp"] == 1 and bm["tn"] == 1
    assert bm["precision"] == 0.5 and bm["recall"] == 0.5 and bm["f1"] == 0.5
    assert bm["fpr"] == 0.5 and abs(bm["balanced_accuracy"] - 0.5) < 1e-9


def test_cache_key_formula_deterministic():
    img = np.zeros((8, 9, 3), dtype=np.uint8)
    k1 = M.cache_keys_for_image(img)
    k2 = M.cache_keys_for_image(img.copy())
    assert k1 == k2 and len(k1[0]) == 24 and len(k1[1]) == 24
    img2 = img.copy(); img2[0, 0, 0] = 1
    assert M.cache_keys_for_image(img2)[0] != k1[0]


def test_component_metrics_and_strong_flags():
    h = w = 32
    mp = np.zeros((h, w), np.float64)
    conf = np.zeros((h, w), np.float64)
    mp[4:12, 4:12] = 0.80       # 8x8 block, mean .8
    conf[4:12, 4:12] = 0.90
    mp[20:24, 20:24] = 0.55     # 4x4 block, mean .55
    conf[20:24, 20:24] = 0.20
    gt = np.zeros((h, w), bool); gt[4:12, 4:12] = True
    sample = {"sample_id": "synthetic", "path": "x", "mask_path": "y"}
    tr = M.component_metrics(mp, conf, sample, "trufor", (w, h, gt, [4, 4, 12, 12]))
    pim = M.component_metrics(mp, None, sample, "pim", (w, h, gt, [4, 4, 12, 12]))
    assert tr["n_components"] == 2 and pim["n_components"] == 2
    top = tr["components"][0]
    assert top["component_id"] == "t1" and top["rank_in_expert"] == 1
    assert abs(top["mean_response"] - 0.80) < 1e-9
    assert abs(top["reliability_mean"] - 0.90) < 1e-9
    assert top["strong_candidate"] is True
    assert abs(top["rank_score"] - 0.80 * np.sqrt(64 / (h * w))) < 1e-9
    assert top["hit_bbox_ge_0.1"] is True and top["mask_iou_gt"] == 1.0
    other = tr["components"][1]
    assert other["strong_candidate"] is False
    assert other["reliability_mean"] == 0.20
    assert pim["components"][0]["reliability_mean"] is None
    assert pim["components"][0]["strong_candidate"] is False
    assert pim["components"][0]["hit_bbox_ge_0.1"] is True
    assert pim["components"][1]["hit_bbox_ge_0.1"] is False


def test_merge_candidates_and_spatial_relations():
    h = w = 40
    tmap = np.zeros((h, w), np.float64); tmap[5:15, 5:15] = 0.80
    pmmap = np.zeros((h, w), np.float64); pmmap[8:18, 8:18] = 0.95
    conf = np.full((h, w), 0.70, np.float64)
    gt = np.zeros((h, w), bool); gt[5:15, 5:15] = True
    s = {"sample_id": "x", "path": "x", "mask_path": "y"}
    tc = M.component_metrics(tmap, conf, s, "trufor", (w, h, gt, [5, 5, 15, 15]))["components"]
    pc = M.component_metrics(pmmap, None, s, "pim", (w, h, gt, [5, 5, 15, 15]))["components"]
    merged = M.merge_candidates(tc, pc, conf, h, w)
    assert len(merged) == 1 and merged[0]["sources"] == ["pim", "trufor"]
    assert merged[0]["candidate_id"] == "c1" and merged[0]["strong_trufor"] and merged[0]["strong_pim"]
    sp = M.spatial_pairs(tc, pc, (w, h, gt, [5, 5, 15, 15]))
    assert len(sp) == 1
    rel = sp[0]
    assert rel["intersection_pixels"] == 49
    assert rel["same_region_actual_mask"] is True
    assert rel["mask_iou"] > 0.0
    # bbox overlap but mask disjoint
    t2 = np.zeros((h, w), np.float64); t2[5:10, 5:9] = 0.8
    p2 = np.zeros((h, w), np.float64); p2[7:12, 7:12] = 0.8
    # these actually intersect at [7:10,7:9]; make truly disjoint but bbox overlap via L-shapes:
    t3 = np.zeros((h, w), np.float64); t3[2:10, 2:4] = 0.8; t3[2:4, 2:10] = 0.8
    p3 = np.zeros((h, w), np.float64); p3[8:16, 8:16] = 0.8
    c3 = M.component_metrics(t3, None, s, "trufor", None)["components"]
    p3c = M.component_metrics(p3, None, s, "pim", None)["components"]
    # bbox of t3 [2,2,10,10], p3 [8,8,16,16] intersect in bbox; masks: t3 has row 2-3 cols2-9 and col2-3 rows2-9; p3 row8-15 col8-15 -> no overlap
    rr = M.spatial_pairs(c3, p3c, None)
    assert rr[0]["bbox_overlap_but_mask_disjoint"] is True
    assert rr[0]["spatial_relation"] == "disjoint"


def test_manifest_and_audit_outputs_cover_scope():
    manifest = json.load(open(OUT / "data_manifest.json"))
    audit = json.load(open(OUT / "data_overlap_and_cache_audit.json"))
    assert manifest["n"] == 340
    assert audit["unique_file_sha256_n"] == 340
    assert audit["by_set"]["orig60"]["raw_n"] == 60
    assert audit["by_set"]["hist200"]["raw_n"] == 200
    assert audit["by_set"]["cross80"]["raw_n"] == 80
    assert audit["labels_and_eligibility"]["eligible_labeled_n"] == 336
    assert audit["labels_and_eligibility"]["edited_n"] == 124
    assert audit["labels_and_eligibility"]["unedited_n"] == 212
    assert audit["cache_audit"]["missing_trufor"] == []
    assert audit["cache_audit"]["missing_pim"] == []
    assert audit["cache_audit"]["trufor_meta_image_sha_match_n"] == 340
    for key in ("orig60__hist200", "orig60__cross80", "hist200__cross80"):
        assert audit["pairwise_overlap"][key]["file_sha256_intersection_n"] == 0
        assert audit["pairwise_overlap"][key]["sample_id_intersection_n"] == 0


def test_required_deliverables_and_workbench_integrity():
    required = [
        "REPORT_14195.md", "evidence_definitions.md", "data_manifest.csv", "data_manifest.json",
        "data_overlap_and_cache_audit.json", "trufor_image_metrics.csv", "trufor_candidate_metrics.csv",
        "trufor_response_reliability_matrix.csv", "trufor_threshold_sweep.csv",
        "pim_candidate_metrics.csv", "pim_threshold_sweep.csv", "dual_expert_spatial_analysis.csv",
        "dual_expert_fusion_comparison.csv", "pim_incremental_value.csv", "mllm_evidence_adoption.csv",
        "mllm_contribution_summary.json", "domain_summary.csv", "threshold_generalization.json",
        "cases_14195.json", "CASE_REVIEW_14195.md", "workbench_14195.html", "workbench_14195.zip",
        "workbench_14195.zip.sha256",
    ]
    for name in required:
        p = OUT / name
        assert p.exists() and p.stat().st_size > 0, name
    assert (OUT / "figures/fig02_trufor_response_reliability_matrix.png").exists()
    html = (OUT / "workbench_14195.html").read_text(encoding="utf-8")
    assert "file://" not in html and "/root/" not in html
    data_js = (OUT / "workbench_14195_assets/data/wb_data.js").read_text(encoding="utf-8")
    data = json.loads(data_js[len("window.WB_DATA = "):].rstrip(";\n"))
    assert len(data["samples"]) == 340 and len(data["cases"]) >= 30
    for c in data["cases"]:
        for k, rel in c["assets"].items():
            assert not str(rel).startswith("/")
            assert (OUT / rel).exists(), (c["sample_id"], k, rel)
    sha_line = (OUT / "workbench_14195.zip.sha256").read_text().split()[0]
    assert hashlib.sha256((OUT / "workbench_14195.zip").read_bytes()).hexdigest() == sha_line
    with zipfile.ZipFile(OUT / "workbench_14195.zip") as z:
        names = set(z.namelist())
        assert "workbench_14195.html" in names
        assert "workbench_14195_assets/data/wb_data.js" in names
        assert any(n.startswith("figures/") for n in names)
        assert any(n.startswith("workbench_14195_assets/cases/") for n in names)
    # optional JS syntax check if node exists
    if subprocess.run(["bash", "-lc", "command -v node"], capture_output=True).returncode == 0:
        import re, tempfile
        s = html.split('<script src="workbench_14195_assets/data/wb_data.js"></script>')[1]
        code = re.search(r"<script>(.*)</script>", s, re.S).group(1)
        p = Path(tempfile.mktemp(suffix=".js")); p.write_text(code, encoding="utf-8")
        rc = subprocess.run(["node", "--check", str(p)], capture_output=True).returncode
        p.unlink()
        assert rc == 0


def test_mllm_primary_counts_consistency():
    d = json.load(open(OUT / "mllm_contribution_summary.json"))
    p = d["primary_combined_A1Fix60_plus_B1primary76"]
    assert p["n"] == 136 and p["edited_n"] == 64 and p["unedited_n"] == 72
    assert sum(p["primary_type_counts"].values()) == 136
    assert d["arm_counts"]["orig60_A1Fix"]["n"] == 60
    assert d["arm_counts"]["cross80_B1_A1Fix"]["n"] == 76
    assert d["arm_counts"]["orig60_A1Fix"]["local_label_correct_n"] == 36
    assert d["arm_counts"]["cross80_B1_A1Fix"]["overall_correct_n"] == 43


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
