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
