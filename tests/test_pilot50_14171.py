"""§14.171 pilot50 manifest/inventory/analysis helper tests (CPU only)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_pilot50_manifests_are_anonymous_and_ordered_two_batches():
    payload = _read(EXP / "manifests/samples_50.json")
    samples = payload["samples"]
    assert len(samples) == 50
    assert [s["batch"] for s in samples].count(1) == 25
    assert [s["batch"] for s in samples].count(2) == 25
    assert [s["order"] for s in samples] == list(range(1, 51))
    for s in samples:
        # Inference manifest must not carry truth/dataset/editor metadata.
        assert set(s.keys()) == {"sample_id", "path", "batch", "order", "label"}
        assert s["label"] == "Unknown"
        assert s["path"].startswith("dataset/pilot50/images/")
        assert (ROOT / s["path"]).exists()
    truth = _read(EXP / "manifests/truth_50.json")
    assert len(truth) == 50
    primary = [t for t in truth if t["score_primary"]]
    assert len(primary) == 46
    assert sum(t["label"] == "Real" for t in primary) == 10
    assert sum(t["label"] == "Fake" for t in primary) == 36
    assert sum(t["local"] == "Tampered" for t in primary) == 31
    assert sum(t["local"] == "Not tampered" for t in primary) == 15
    assert {t["dataset"] for t in truth if not t["score_primary"]} == {"CORD"}


def test_dataset_inventory_file_and_ignore_entries():
    inv = EXP / "DATASET_INVENTORY.md"
    assert inv.exists()
    text = inv.read_text(encoding="utf-8")
    for name in ("FakeFlickr", "DocTamper", "OpenForensics", "CORD",
                 "COVERAGE", "pilot50", "GenImage", "MNW", "AutoSplice",
                 "Columbia", "EditBench"):
        assert name in text
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pat in ("dataset/FakeFlickr/", "dataset/DocTamper/",
                "dataset/OpenForensics/", "dataset/CORD/",
                "dataset/COVERAGE/", "dataset/pilot50/",
                "dataset/SHA256SUMS.txt"):
        assert pat in gi


def test_pilot50_analysis_helpers():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import analyze_pilot50_14171 as A
    # PRF project convention: recall/TNR keep abstain in denominators; precision decisive.
    truth_pos = [True, True, False, False]
    pred_pos = [True, False, True, False]
    abstain = [False, True, False, False]   # one positive truth abstains
    error = [False, False, False, False]
    m = A._prf_metrics(truth_pos, pred_pos, abstain, error)
    assert m["tp"] == 1 and m["fp"] == 1
    assert m["recall"] == 0.5          # 1 / all 2 positives (abstain in denom)
    assert m["tnr"] == 0.5             # 1 / all 2 negatives (one FP)
    assert m["precision"] == 0.5
    assert m["balanced_accuracy"] == 0.5
    assert A._outcome("Uncertain", "Fake") == "active_abstain"
    assert A._outcome("Fake", "Fake") == "correct"
    assert A._outcome("Real", "Fake") == "error"
    assert A._outcome(None, "Fake") == "protocol_failure"
    # mask coverage helper
    import numpy as np
    mask = (10, 10, np.zeros((10, 10), bool), [0, 0, 10, 10])
    mask[2][0:5, 0:5] = True
    # bbox covers half of image width (x 0..500 = pixels 0..5), mask 5x5 fully covered
    assert A._bbox_mask_coverage([0, 0, 1000, 500], mask) == 1.0


def test_pilot50_analysis_outputs_and_report_structure():
    summary = _read(EXP / "analysis/summary.json")
    assert summary["primary_n"] == 46
    assert summary["cord_observation_n"] == 4
    assert summary["overall"]["A_probe"]["n"] == 46
    assert summary["overall"]["D_fast"]["n"] == 46
    assert summary["overall"]["E_deep"]["n"] == 46
    assert summary["local"]["B_trufor"]["n"] == 46
    assert summary["local"]["E_deep"]["n"] == 46
    ea = summary["error_attribution"]
    assert "delivered_candidates" in ea and "pim_summary" in ea
    assert ea["pim_summary"]["E_deep"]["called_n"] == 2
    assert "E_delivered_strong_not_adopted" in ea["counts"]
    report = (EXP / "REPORT.md").read_text(encoding="utf-8")
    for sec in ("## 2. 六.1", "## 3. 六.2", "## 4. 六.3",
                "## 5. 六.4", "## 6. 七", "## 7. 八",
                "### Q1.", "### Q2.", "### Q3.", "### Q4.",
                "### Q5.", "### Q6.", "### Q7.",
                "## 9. 主要问题清单", "## 10. 交付物与验证"):
        assert sec in report
    # Workbench + raw-image zip are cloud-only artifacts (ignored by git); do not require them in tests.
