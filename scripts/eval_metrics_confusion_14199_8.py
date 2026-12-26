#!/usr/bin/env python3
"""§14.199.8 exact confusion-matrix metrics (no rounded intermediates).

Definitions:
* Overall class metrics: truth classes Real/Fake; predictions Real/Fake are
  accepted labels; Uncertain and SYSTEM_FAILURE stay in the truth-class
  denominator (recall) and in the overall denominator, but are not counted
  as predicted Real/Fake for precision.
* Precision(Real) = TP_real / (TP_real + truth_Fake_pred_Real)
* Precision(Fake) = TP_Fake / (TP_Fake + truth_Real_pred_Fake)
* Recall(class) = TP_class / all truth samples of that class.
* F1 = 2*P*R/(P+R) computed from unrounded P and R.
* Local metrics: Tampered/Not tampered with explicit FN split into
  wrong_Not_tampered, Uncertain, SYSTEM_FAILURE; F1 uses unrounded P/R.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

SYSTEM_FAILURE = "SYSTEM_FAILURE"


def _ratio(num: int, den: int) -> Optional[float]:
    if not den:
        return None
    return float(num) / float(den)


def _r4(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 4)


def _f1_exact(tp: int, precision: Optional[float], recall: Optional[float]) -> Optional[float]:
    if precision is None or recall is None:
        return None
    if precision + recall == 0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def _prf_from_counts(tp: int, pred_pos: int, truth_pos: int) -> Dict[str, Optional[float]]:
    p = _ratio(tp, pred_pos)
    r = _ratio(tp, truth_pos)
    f = _f1_exact(tp, p, r)
    return {"precision": _r4(p), "recall": _r4(r), "f1": _r4(f),
            "_precision_raw": p, "_recall_raw": r, "_f1_raw": f}


def overall_class_metrics(rows: Iterable[dict], pred_key: str = "formal_overall",
                          truth_key: str = "truth_overall") -> Dict:
    """Exact confusion-matrix metrics for Real/Fake overall classification."""
    real_tp = real_fn_as_fake = real_abstain = real_sf = 0
    fake_tp = fake_fn_as_real = fake_abstain = fake_sf = 0
    other = 0
    for r in rows:
        t = r.get(truth_key)
        p = r.get(pred_key)
        if t == "Real":
            if p == "Real":
                real_tp += 1
            elif p == "Fake":
                real_fn_as_fake += 1
            elif p == "Uncertain":
                real_abstain += 1
            elif p == SYSTEM_FAILURE or p is None:
                real_sf += 1
            else:
                other += 1
        elif t == "Fake":
            if p == "Fake":
                fake_tp += 1
            elif p == "Real":
                fake_fn_as_real += 1
            elif p == "Uncertain":
                fake_abstain += 1
            elif p == SYSTEM_FAILURE or p is None:
                fake_sf += 1
            else:
                other += 1
    real_n = real_tp + real_fn_as_fake + real_abstain + real_sf
    fake_n = fake_tp + fake_fn_as_real + fake_abstain + fake_sf
    n = real_n + fake_n
    correct = real_tp + fake_tp
    wrong = real_fn_as_fake + fake_fn_as_real
    abstain = real_abstain + fake_abstain
    sf = real_sf + fake_sf
    predicted_real = real_tp + fake_fn_as_real
    predicted_fake = fake_tp + real_fn_as_fake
    real_prf = _prf_from_counts(real_tp, predicted_real, real_n)
    fake_prf = _prf_from_counts(fake_tp, predicted_fake, fake_n)
    fake_miss = fake_fn_as_real + fake_abstain + fake_sf  # every Fake truth not accepted as Fake
    return {
        "n": n,
        "real_n": real_n, "fake_n": fake_n, "other_label_n": other,
        "correct": correct, "wrong": wrong, "abstain": abstain, "system_failure": sf,
        "accuracy": _r4(_ratio(correct, n)),
        "wrong_rate": _r4(_ratio(wrong, n)),
        "abstain_rate": _r4(_ratio(abstain, n)),
        "system_failure_rate": _r4(_ratio(sf, n)),
        "valid_answer_accuracy": _r4(_ratio(correct, correct + wrong)),
        # explicit confusion matrix (accepted predictions + abstain/SF)
        "confusion": {
            "truth_real": {
                "pred_real": real_tp, "pred_fake": real_fn_as_fake,
                "pred_uncertain": real_abstain,
                "pred_system_failure": real_sf, "total": real_n,
            },
            "truth_fake": {
                "pred_real": fake_fn_as_real, "pred_fake": fake_tp,
                "pred_uncertain": fake_abstain,
                "pred_system_failure": fake_sf, "total": fake_n,
            },
        },
        "predicted_real_n": predicted_real,
        "predicted_fake_n": predicted_fake,
        # unambiguous aliases and backwards-compatible counts/names
        "real_tp": real_tp,
        "real_fn_as_fake": real_fn_as_fake,
        "real_fn_as_fake_rate": _r4(_ratio(real_fn_as_fake, real_n)),
        "real_correct": real_tp,
        "real_fp": real_fn_as_fake,  # historical alias: truth Real -> pred Fake
        "real_fp_rate": _r4(_ratio(real_fn_as_fake, real_n)),
        "real_abstain": real_abstain,
        "real_abstain_rate": _r4(_ratio(real_abstain, real_n)),
        "real_system_failure": real_sf,
        "fake_tp": fake_tp,
        "fake_fn_as_real": fake_fn_as_real,
        "fake_fn_as_real_rate": _r4(_ratio(fake_fn_as_real, fake_n)),
        "fake_correct": fake_tp,
        "fake_wrong": fake_fn_as_real,  # historical alias: truth Fake -> pred Real
        "fake_wrong_rate": _r4(_ratio(fake_fn_as_real, fake_n)),
        "fake_miss": fake_miss,
        "fake_miss_rate": _r4(_ratio(fake_miss, fake_n)),
        "fake_abstain": fake_abstain,
        "fake_abstain_rate": _r4(_ratio(fake_abstain, fake_n)),
        "fake_system_failure": fake_sf,
        "real_precision": real_prf["precision"],
        "real_recall": real_prf["recall"],
        "real_f1": real_prf["f1"],
        "fake_precision": fake_prf["precision"],
        "fake_recall": fake_prf["recall"],
        "fake_f1": fake_prf["f1"],
        "real_confusion": {
            "tp": real_tp, "fp": fake_fn_as_real,
            "fn_as_fake": real_fn_as_fake, "fn_abstain": real_abstain,
            "fn_system_failure": real_sf,
            "predicted_positive_n": predicted_real, "truth_positive_n": real_n,
        },
        "fake_confusion": {
            "tp": fake_tp, "fp": real_fn_as_fake,
            "fn_as_real": fake_fn_as_real, "fn_abstain": fake_abstain,
            "fn_system_failure": fake_sf,
            "predicted_positive_n": predicted_fake, "truth_positive_n": fake_n,
        },
    }


def local_detection_metrics(rows: Iterable[dict], pred_key: str = "formal_local",
                            truth_key: str = "truth_local") -> Dict:
    """Exact local Tampered/Not tampered metrics with explicit FN splits."""
    edited = unedited = 0
    tp = fp = tn = 0
    fn_wrong_not_tampered = fn_uncertain = fn_sf = 0
    unedited_uncertain = unedited_sf = 0
    both_correct = 0
    for r in rows:
        t = r.get(truth_key)
        p = r.get(pred_key)
        if t == "Tampered":
            edited += 1
            if p == "Tampered":
                tp += 1
            elif p == "Not tampered":
                fn_wrong_not_tampered += 1
            elif p == "Uncertain":
                fn_uncertain += 1
            else:
                fn_sf += 1
            if r.get("truth_overall") in ("Real", "Fake") and p == "Tampered" \
                    and r.get("formal_overall") == r.get("truth_overall"):
                both_correct += 1
        elif t == "Not tampered":
            unedited += 1
            if p == "Tampered":
                fp += 1
            elif p == "Not tampered":
                tn += 1
                if r.get("truth_overall") in ("Real", "Fake") \
                        and r.get("formal_overall") == r.get("truth_overall"):
                    both_correct += 1
            elif p == "Uncertain":
                unedited_uncertain += 1
            else:
                unedited_sf += 1
    n = edited + unedited
    fn_total = edited - tp  # explicit miss + uncertain + SF
    pred_tampered = tp + fp
    pred_not_tampered = fn_wrong_not_tampered + tn
    prf = _prf_from_counts(tp, pred_tampered, edited)
    local_uncertain = fn_uncertain + unedited_uncertain
    local_sf = fn_sf + unedited_sf
    return {
        "n": n, "edited_n": edited, "unedited_n": unedited,
        "tp": tp, "fp": fp, "tn": tn,
        "fn": fn_total,
        "fn_explicit_not_tampered": fn_wrong_not_tampered,
        "fn_uncertain": fn_uncertain,
        "fn_system_failure": fn_sf,
        "fn_definition": "fn = edited - tp = fn_explicit_not_tampered + fn_uncertain + fn_system_failure",
        "fn_explicit_miss_rate": _r4(_ratio(fn_wrong_not_tampered, edited)),
        "fn_all_non_tp_rate": _r4(_ratio(fn_total, edited)),
        "fn_uncertain_rate": _r4(_ratio(fn_uncertain, edited)),
        "fn_system_failure_rate": _r4(_ratio(fn_sf, edited)),
        "edited_abstain": fn_uncertain,
        "unedited_abstain": unedited_uncertain,
        "edited_system_failure": fn_sf,
        "unedited_system_failure": unedited_sf,
        "abstain": local_uncertain,
        "abstain_rate": _r4(_ratio(local_uncertain, n)),
        "system_failure": local_sf,
        "system_failure_rate": _r4(_ratio(local_sf, n)),
        "precision": prf["precision"],
        "recall": prf["recall"],
        "f1": prf["f1"],
        "accuracy": _r4(_ratio(tp + tn, n)),
        "tampered_detection_rate": prf["recall"],
        "unedited_fp_rate": _r4(_ratio(fp, unedited)),
        "precision_excluding_abstain_sf": _r4(_ratio(tp, tp + fp)),
        "both_correct": both_correct,
        "predicted_tampered_n": pred_tampered,
        "predicted_not_tampered_n": pred_not_tampered,
        "confusion": {
            "truth_tampered": {
                "pred_tampered": tp,
                "pred_not_tampered": fn_wrong_not_tampered,
                "pred_uncertain": fn_uncertain,
                "pred_system_failure": fn_sf, "total": edited,
            },
            "truth_not_tampered": {
                "pred_tampered": fp,
                "pred_not_tampered": tn,
                "pred_uncertain": unedited_uncertain,
                "pred_system_failure": unedited_sf, "total": unedited,
            },
        },
        "tampered_confusion": {
            "tp": tp, "fp": fp, "fn": fn_total,
            "fn_explicit_not_tampered": fn_wrong_not_tampered,
            "fn_uncertain": fn_uncertain, "fn_system_failure": fn_sf,
            "tn": tn, "predicted_tampered_n": pred_tampered,
            "truth_tampered_n": edited,
        },
    }


def binary_prf_counts(tp: int, fp: int, fn: int, tn: int) -> Dict:
    """Precision/recall/F1/accuracy from a binary confusion matrix (exact F1)."""
    n = tp + fp + fn + tn
    prf = _prf_from_counts(tp, tp + fp, tp + fn)
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": prf["precision"], "recall": prf["recall"],
        "f1": prf["f1"], "accuracy": _r4(_ratio(tp + tn, n)),
    }


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value for discordant counts b,c under p=0.5."""
    import math
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2.0 * sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, p)


def paired_bootstrap_ci(ids: List[str], correct_a: Dict[str, bool],
                        correct_b: Dict[str, bool], *, seed: int = 0,
                        n_boot: int = 2000) -> Optional[Tuple[float, float]]:
    """Percentile paired bootstrap CI for accuracy(B)-accuracy(A) in pp."""
    import random
    if not ids:
        return None
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sample = [rng.choice(ids) for _ in ids]
        ca = sum(1 for sid in sample if correct_a.get(sid))
        cb = sum(1 for sid in sample if correct_b.get(sid))
        diffs.append((cb - ca) / len(ids) * 100.0)
    diffs.sort()
    lo = diffs[int(0.025 * (len(diffs) - 1))]
    hi = diffs[int(0.975 * (len(diffs) - 1))]
    return round(lo, 2), round(hi, 2)
