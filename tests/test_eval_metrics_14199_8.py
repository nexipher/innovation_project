"""§14.199.8 tests: exact confusion-matrix Real/Fake and local metrics."""
from __future__ import annotations

import collections
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_metrics_confusion_14199_8 as M  # noqa: E402


def make_rows(truth_of, pred_of):
    return [{"truth_overall": truth_of[i], "formal_overall": pred_of[i],
             "raw_overall": pred_of[i], "truth_local": "",
             "formal_local": None}
            for i in range(len(truth_of))]


def rows_from_counts(*, real_tp=0, real_fn_as_fake=0, real_abstain=0,
                     real_sf=0, fake_tp=0, fake_fn_as_real=0,
                     fake_abstain=0, fake_sf=0):
    t, p = [], []
    # explicit mapping by block
    mapping = [
        ("Real", "Real", real_tp),
        ("Real", "Fake", real_fn_as_fake),
        ("Real", "Uncertain", real_abstain),
        ("Real", M.SYSTEM_FAILURE, real_sf),
        ("Fake", "Fake", fake_tp),
        ("Fake", "Real", fake_fn_as_real),
        ("Fake", "Uncertain", fake_abstain),
        ("Fake", M.SYSTEM_FAILURE, fake_sf),
    ]
    for truth, pred, n in mapping:
        t.extend([truth] * n)
        p.extend([pred] * n)
    return make_rows(t, p)


# Independent implementation: build confusion table then derive P/R/F1.
def independent_overall(rows):
    tab = collections.Counter((r["truth_overall"], r["formal_overall"])
                              for r in rows)
    real_n = sum(v for (t, _), v in tab.items() if t == "Real")
    fake_n = sum(v for (t, _), v in tab.items() if t == "Fake")
    rtp = tab[("Real", "Real")]
    ftp = tab[("Fake", "Fake")]
    pred_real = sum(v for (_, p), v in tab.items() if p == "Real")
    pred_fake = sum(v for (_, p), v in tab.items() if p == "Fake")
    def stats(tp, pred, truth):
        p = tp / pred if pred else None
        r = tp / truth if truth else None
        if p is None or r is None:
            f = None
        elif p + r == 0:
            f = 0.0
        else:
            f = 2 * p * r / (p + r)
        return p, r, f
    rp, rr, rf = stats(rtp, pred_real, real_n)
    fp, fr, ff = stats(ftp, pred_fake, fake_n)
    return real_n, fake_n, rtp, ftp, pred_real, pred_fake, rp, rr, rf, fp, fr, ff


@pytest.mark.parametrize("name,args,expected", [
    ("PROBE", dict(real_tp=69, real_fn_as_fake=1, fake_tp=85, fake_fn_as_real=95),
     (0.4207, 0.5897, 0.9884, 0.6391)),
    ("A1", dict(real_tp=68, real_fn_as_fake=1, real_abstain=0, real_sf=1,
                fake_tp=100, fake_fn_as_real=74, fake_abstain=6, fake_sf=0),
     (0.4789, 0.6415, 0.9901, 0.7117)),
    ("A3", dict(real_tp=67, real_fn_as_fake=2, real_abstain=1, real_sf=0,
                fake_tp=107, fake_fn_as_real=65, fake_abstain=8, fake_sf=0),
     (0.5076, 0.6634, 0.9817, 0.7405)),
    ("B0B2", dict(real_tp=60, real_fn_as_fake=5, real_abstain=2, real_sf=3,
                  fake_tp=105, fake_fn_as_real=59, fake_abstain=11, fake_sf=5),
     (0.5042, 0.6349, 0.9545, 0.7241)),
])
def test_expected_formal250_class_metrics(name, args, expected):
    m = M.overall_class_metrics(rows_from_counts(**args))
    got = (m["real_precision"], m["real_f1"], m["fake_precision"], m["fake_f1"])
    assert got == pytest.approx(expected, abs=1e-4), name
    # Independent cross-check from raw confusion table.
    ind = independent_overall(rows_from_counts(**args))
    assert got == pytest.approx((ind[6], ind[8], ind[9], ind[11]), abs=1e-4)


def test_asymmetric_error_counts_use_predicted_class_denominators():
    # Real: 40 TP, 2 truth Real -> Fake, 1 abstain, 1 SF
    # Fake: 10 TP, 8 truth Fake -> Real, 2 abstain, 0 SF
    rows = rows_from_counts(real_tp=40, real_fn_as_fake=2, real_abstain=1,
                            real_sf=1, fake_tp=10, fake_fn_as_real=8,
                            fake_abstain=2, fake_sf=0)
    m = M.overall_class_metrics(rows)
    assert m["real_precision"] == round(40 / 48, 4)
    assert m["fake_precision"] == round(10 / 12, 4)
    # Explicitly guard against the old swapped formulas.
    assert m["real_precision"] != round(40 / 42, 4)
    assert m["fake_precision"] != round(10 / 18, 4)
    assert m["real_recall"] == round(40 / 44, 4)
    assert m["fake_recall"] == round(10 / 20, 4)
    assert m["real_f1"] == round(2 * (40 / 48) * (40 / 44) /
                                 ((40 / 48) + (40 / 44)), 4)
    assert m["fake_f1"] == round(2 * (10 / 12) * (10 / 20) /
                                 ((10 / 12) + (10 / 20)), 4)
    assert m["correct"] == 50 and m["wrong"] == 10
    assert m["abstain"] == 3 and m["system_failure"] == 1
    assert m["confusion"]["truth_real"]["pred_fake"] == 2
    assert m["confusion"]["truth_fake"]["pred_real"] == 8
    assert m["predicted_real_n"] == 48
    assert m["predicted_fake_n"] == 12


def test_abstain_system_failure_kept_in_recall_and_overall_denominator():
    rows = rows_from_counts(real_tp=8, real_abstain=1, real_sf=1,
                            fake_tp=6, fake_abstain=2, fake_sf=2)
    m = M.overall_class_metrics(rows)
    assert m["n"] == 20
    assert m["accuracy"] == 14 / 20
    assert m["real_recall"] == 8 / 10
    assert m["fake_recall"] == 6 / 10
    assert m["predicted_real_n"] == 8  # abstain/SF not counted as predicted class
    assert m["predicted_fake_n"] == 6
    assert m["valid_answer_accuracy"] == 1.0
    assert m["abstain_rate"] == 3 / 20
    assert m["system_failure_rate"] == 3 / 20


def test_class_imbalance_exact_counts():
    rows = rows_from_counts(real_tp=2, real_fn_as_fake=1, fake_tp=88,
                            fake_fn_as_real=9)
    m = M.overall_class_metrics(rows)
    assert m["n"] == 100
    assert m["accuracy"] == 90 / 100
    assert m["real_precision"] == round(2 / 11, 4)
    assert m["fake_precision"] == round(88 / 89, 4)
    assert m["real_recall"] == round(2 / 3, 4)
    assert m["fake_recall"] == round(88 / 97, 4)
    ind = independent_overall(rows)
    assert (m["real_precision"], m["real_f1"], m["fake_precision"], m["fake_f1"]) == \
        pytest.approx((ind[6], ind[8], ind[9], ind[11]), abs=1e-4)


def test_all_correct_and_no_positive_prediction():
    rows = rows_from_counts(real_tp=3, fake_tp=7)
    m = M.overall_class_metrics(rows)
    assert (m["real_precision"], m["real_recall"], m["real_f1"]) == (1.0, 1.0, 1.0)
    assert (m["fake_precision"], m["fake_recall"], m["fake_f1"]) == (1.0, 1.0, 1.0)
    assert m["accuracy"] == 1.0 and m["wrong"] == 0
    # No predicted Real (all Real truth -> Fake; Fake -> Fake)
    rows2 = rows_from_counts(real_fn_as_fake=3, fake_tp=7)
    m2 = M.overall_class_metrics(rows2)
    assert m2["predicted_real_n"] == 0
    assert m2["real_precision"] is None and m2["real_f1"] is None
    assert m2["real_recall"] == 0.0
    assert m2["fake_precision"] == 0.7
    assert m2["fake_recall"] == 1.0
    assert m2["fake_f1"] == round(2 * 0.7 * 1.0 / 1.7, 4)
    # No predicted Fake (all -> Real)
    rows3 = rows_from_counts(real_tp=3, fake_fn_as_real=7)
    m3 = M.overall_class_metrics(rows3)
    assert m3["predicted_fake_n"] == 0
    assert m3["fake_precision"] is None and m3["fake_f1"] is None
    assert m3["fake_recall"] == 0.0
    assert m3["real_precision"] == 0.3
    assert m3["real_recall"] == 1.0
    assert m3["real_f1"] == round(6 / 13, 4)


def test_unrounded_intermediates_match_count_formula():
    # real_tp=1, real_n=5 => recall=1/5; predicted Real=1+5=6 => P=1/6;
    # exact F1 = 2*TP/(pred_pos+truth_pos) = 2/(6+5) = 2/11.
    rows = rows_from_counts(real_tp=1, real_fn_as_fake=4, fake_tp=7,
                            fake_fn_as_real=5)
    m = M.overall_class_metrics(rows)
    assert m["real_precision"] == round(1 / 6, 4)
    assert m["real_recall"] == round(1 / 5, 4)
    assert m["real_f1"] == round(2 / 11, 4)
    assert m["fake_precision"] == round(7 / 11, 4)
    assert m["fake_recall"] == round(7 / 12, 4)
    assert m["fake_f1"] == round(14 / 23, 4)


def test_local_metrics_confusion_and_fn_split():
    rows = []
    truth_l = ["Tampered", "Tampered", "Tampered", "Tampered",
               "Not tampered", "Not tampered", "Not tampered", "Not tampered"]
    pred_l = ["Tampered", "Not tampered", "Uncertain", M.SYSTEM_FAILURE,
              "Tampered", "Not tampered", "Uncertain", M.SYSTEM_FAILURE]
    for t, p in zip(truth_l, pred_l):
        rows.append({"truth_local": t, "formal_local": p,
                     "truth_overall": "Fake" if t == "Tampered" else "Real",
                     "formal_overall": "Fake" if p == "Tampered" else (
                         "Uncertain" if p == "Uncertain" else (
                             M.SYSTEM_FAILURE if p == M.SYSTEM_FAILURE else "Real"))})
    lm = M.local_detection_metrics(rows)
    assert lm["edited_n"] == 4 and lm["unedited_n"] == 4
    assert lm["tp"] == 1 and lm["fp"] == 1 and lm["tn"] == 1
    assert lm["fn_explicit_not_tampered"] == 1
    assert lm["fn_uncertain"] == 1
    assert lm["fn_system_failure"] == 1
    assert lm["fn"] == 3 == (lm["fn_explicit_not_tampered"]
                             + lm["fn_uncertain"] + lm["fn_system_failure"])
    assert lm["precision"] == round(1 / 2, 4)
    assert lm["recall"] == round(1 / 4, 4)
    assert lm["f1"] == round(2 * 0.5 * 0.25 / 0.75, 4)
    assert lm["accuracy"] == round(2 / 8, 4)
    assert lm["confusion"]["truth_tampered"]["pred_uncertain"] == 1
    assert lm["both_correct"] == 2


def test_local_no_tampered_predictions_and_all_correct():
    rows = [{"truth_local": "Tampered", "formal_local": "Not tampered"},
            {"truth_local": "Not tampered", "formal_local": "Not tampered"}]
    lm = M.local_detection_metrics(rows)
    assert lm["precision"] is None and lm["f1"] is None
    assert lm["recall"] == 0.0
    assert lm["tp"] == 0 and lm["fp"] == 0
    rows_ok = [{"truth_local": "Tampered", "formal_local": "Tampered"},
               {"truth_local": "Not tampered", "formal_local": "Not tampered"}]
    ok = M.local_detection_metrics(rows_ok)
    assert (ok["precision"], ok["recall"], ok["f1"], ok["accuracy"]) == (1.0, 1.0, 1.0, 1.0)
    assert ok["fn"] == 0


def test_binary_prf_counts_exact_and_no_positive():
    m = M.binary_prf_counts(51, 9, 79, 111)
    assert m["precision"] == round(51 / 60, 4)
    assert m["recall"] == round(51 / 130, 4)
    assert m["f1"] == round(2 * 51 / (60 + 130), 4)
    no_pos = M.binary_prf_counts(0, 0, 5, 10)
    assert no_pos["precision"] is None and no_pos["f1"] is None
    assert no_pos["recall"] == 0.0


def test_mcnemar_exact_values():
    assert M.mcnemar_exact_two_sided(0, 0) == 1.0
    assert M.mcnemar_exact_two_sided(0, 5) == pytest.approx(0.0625)
    assert M.mcnemar_exact_two_sided(13, 7) == pytest.approx(0.263176, abs=1e-6)
    # symmetry
    assert M.mcnemar_exact_two_sided(7, 13) == M.mcnemar_exact_two_sided(13, 7)


def test_paired_bootstrap_ci_edges():
    ids = [f"s{i}" for i in range(10)]
    same = {sid: True for sid in ids}
    assert M.paired_bootstrap_ci(ids, same, same) == (0.0, 0.0)
    better = {sid: (i < 3) for i, sid in enumerate(ids)}
    ci = M.paired_bootstrap_ci(ids, better, same)
    assert ci is not None and ci[0] <= ci[1]


def test_independent_cross_check_random_scenarios():
    rng = random.Random(42)
    for _ in range(30):
        n = rng.randint(5, 80)
        truth = [rng.choice(["Real", "Fake"]) for _ in range(n)]
        pred = [rng.choice(["Real", "Fake", "Uncertain", M.SYSTEM_FAILURE])
                for _ in range(n)]
        rows = make_rows(truth, pred)
        m = M.overall_class_metrics(rows)
        ind = independent_overall(rows)
        assert (m["real_n"], m["fake_n"], m["real_tp"], m["fake_tp"],
                m["predicted_real_n"], m["predicted_fake_n"]) == ind[:6]
        assert (m["real_precision"], m["real_recall"], m["real_f1"],
                m["fake_precision"], m["fake_recall"], m["fake_f1"]) == \
            pytest.approx(ind[6:], abs=1e-4, nan_ok=True)
