#!/usr/bin/env python3
"""§14.200.2 Stage 2: quota-constrained stratified selection (2000 + 200 reserve).

Uses Stage 1 unified source pools; enforces exact module/truth/dataset-source
quotas, source/base/page-group exclusivity across formal AND reserve,
generator/editor/platform/split balance, and content-target greedy balancing.
No model/expert inference; deterministic seed.
"""
from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import (EXP, WORK, SEED, CONTENT_CLASSES, jload, jwrite, status_now)

POOLS = WORK / "pools"

# Formal content targets (truth x 6 classes) from user §14.200.2
TARGETS = {
    "R": dict(zip(CONTENT_CLASSES, [160, 160, 130, 110, 120, 120])),
    "G": dict(zip(CONTENT_CLASSES, [80, 40, 80, 70, 70, 60])),
    "T": dict(zip(CONTENT_CLASSES, [130, 140, 110, 95, 85, 90])),
    "E": dict(zip(CONTENT_CLASSES, [30, 10, 30, 25, 25, 30])),
}
RESERVE_TRUTH_TOTALS = {"R": 80, "G": 40, "T": 65, "E": 15}
MODULE_TARGETS = {
    "M1_whole_400": (400, {"R": 200, "G": 200}),
    "M2_local_600": (600, {"R": 250, "T": 350}),
    "M3_cross_1000": (1000, {"R": 350, "G": 200, "T": 300, "E": 150}),
}


def derive_reserve_targets():
    out = {}
    for truth, total in RESERVE_TRUTH_TOTALS.items():
        raw = {c: TARGETS[truth][c] * total / sum(TARGETS[truth].values())
               for c in CONTENT_CLASSES}
        base = {c: int(raw[c]) for c in CONTENT_CLASSES}
        rem = total - sum(base.values())
        frac = sorted(CONTENT_CLASSES, key=lambda c: (-(raw[c] - base[c]), c))
        for c in frac[:rem]:
            base[c] += 1
        out[truth] = base
    return out


def S(slot, module, quota_row, subquota, planned_dataset, dataset, truth, count,
      *, reserve=False, filters=None, pred=None, balance_key=None,
      balance_name=None, planned_truth=None, substitution=False, note=""):
    return {
        "slot": slot, "module": module, "quota_row": quota_row,
        "subquota": subquota, "planned_dataset": planned_dataset,
        "dataset": dataset, "truth_group": truth, "count": int(count),
        "reserve": bool(reserve), "filters": filters or [], "pred": pred,
        "balance_key": balance_key, "balance_name": balance_name,
        "planned_truth": planned_truth or truth,
        "substitution": substitution, "note": note,
    }


def formal_slots():
    sl = []
    def add(*a, **k): sl.append(S(*a, **k))
    M1 = "M1_whole_400"; M2 = "M2_local_600"; M3 = "M3_cross_1000"
    # --- M1 400 ---
    add("M1_GenImage_R", M1, "GenImage", "M1_GenImage", "GenImage", "GenImage", "R", 19)
    add("M1_GenImage_G", M1, "GenImage", "M1_GenImage", "GenImage", "GenImage", "G", 28)
    gens = ["dalle2", "dalle3", "firefly", "glide", "midjourney-v5",
            "stable-diffusion-1-3", "stable-diffusion-1-4", "stable-diffusion-2",
            "stable-diffusion-xl"]
    quotas = {g: 5 if i < 4 else 4 for i, g in enumerate(gens)}
    for g, n in quotas.items():
        add(f"M1_Synthbuster_G_{g}", M1, "Synthbuster/RAISE-1k", "M1_Synthbuster",
            "Synthbuster/RAISE-1k", "Synthbuster/RAISE-1k", "G", n,
            filters=[("dataset", "Synthbuster/RAISE-1k"),
                     ("subsource", "Synthbuster_fake"),
                     ("meta.generator", g)],
            balance_key="meta.generator", balance_name="synth_generator")
    add("M1_Synthbuster_R", M1, "Synthbuster/RAISE-1k", "M1_Synthbuster",
        "Synthbuster/RAISE-1k", "Synthbuster/RAISE-1k", "R", 40,
        filters=[("subsource", "RAISE-1k_real")])
    add("M1_Chameleon_R", M1, "Chameleon", "M1_Chameleon", "Chameleon", "Chameleon", "R", 40)
    add("M1_Chameleon_G", M1, "Chameleon", "M1_Chameleon", "Chameleon", "Chameleon", "G", 52)
    add("M1_AIGI_R", M1, "AIGI-Bench", "M1_AIGI-Bench", "AIGI-Bench", "AIGI-Bench", "R", 40)
    add("M1_AIGI_G", M1, "AIGI-Bench", "M1_AIGI-Bench", "AIGI-Bench", "AIGI-Bench", "G", 40)
    add("M1_WildRF_R", M1, "WildRF", "M1_WildRF", "WildRF", "WildRF", "R", 61,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("M1_WildRF_G", M1, "WildRF", "M1_WildRF", "WildRF", "WildRF", "G", 40,
        balance_key="meta.platform", balance_name="wildrf_platform")
    # --- M2 600 ---
    add("M2_Columbia_R", M2, "Columbia", "M2_Columbia", "Columbia", "Columbia", "R", 31)
    add("M2_Columbia_T", M2, "Columbia", "M2_Columbia", "Columbia", "Columbia", "T", 29)
    add("M2_CASIA_R", M2, "CASIA", "M2_CASIA", "CASIA", "CASIA", "R", 30)
    add("M2_CASIA_T_CM", M2, "CASIA", "M2_CASIA", "CASIA", "CASIA", "T", 25,
        filters=[("meta.operation", "copy_move")], balance_key="meta.base_primary",
        balance_name="casia_primary")
    add("M2_CASIA_T_Sp", M2, "CASIA", "M2_CASIA", "CASIA", "CASIA", "T", 25,
        filters=[("meta.operation", "splicing")], balance_key="meta.base_primary",
        balance_name="casia_primary")
    add("M2_COVERAGE_R", M2, "COVERAGE", "M2_COVERAGE", "COVERAGE", "COVERAGE", "R", 25)
    add("M2_COVERAGE_T", M2, "COVERAGE", "M2_COVERAGE", "COVERAGE", "COVERAGE", "T", 35)
    add("M2_Korus_R", M2, "Korus", "M2_Korus", "Korus", "Korus", "R", 30,
        balance_key="meta.camera", balance_name="korus_camera")
    add("M2_Korus_T", M2, "Korus", "M2_Korus", "Korus", "Korus", "T", 60,
        balance_key="meta.camera", balance_name="korus_camera")
    add("M2_IMD2020_R", M2, "IMD2020", "M2_IMD2020", "IMD2020", "IMD2020", "R", 65)
    add("M2_IMD2020_T", M2, "IMD2020", "M2_IMD2020", "IMD2020", "IMD2020", "T", 45)
    add("M2_CoCoGlide_R", M2, "CoCoGlide", "M2_CoCoGlide", "CoCoGlide", "CoCoGlide", "R", 60)
    add("M2_CoCoGlide_T", M2, "CoCoGlide", "M2_CoCoGlide", "CoCoGlide", "CoCoGlide", "T", 60)
    add("M2_OpenForensics_R", M2, "OpenForensics", "M2_OpenForensics", "OpenForensics", "OpenForensics", "R", 9)
    add("M2_OpenForensics_T", M2, "OpenForensics", "M2_OpenForensics", "OpenForensics", "OpenForensics", "T", 71)
    # --- M3 1000 ---
    add("M3_FakeFlickr_main_R", M3, "FakeFlickr", "M3_FakeFlickr_main", "FakeFlickr", "FakeFlickr", "R", 30)
    add("M3_FakeFlickr_main_G_flux", M3, "FakeFlickr", "M3_FakeFlickr_main", "FakeFlickr", "FakeFlickr", "G", 20,
        filters=[("meta.base", "flux_1_dev"), ("meta.editor", "none")])
    add("M3_FakeFlickr_main_G_sd", M3, "FakeFlickr", "M3_FakeFlickr_main", "FakeFlickr", "FakeFlickr", "G", 20,
        filters=[("meta.base", "sd_3_5_large"), ("meta.editor", "none")])
    add("M3_FakeFlickr_main_T_flux", M3, "FakeFlickr", "M3_FakeFlickr_main", "FakeFlickr", "FakeFlickr", "T", 15,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "flux_fill")])
    add("M3_FakeFlickr_main_T_sdxl", M3, "FakeFlickr", "M3_FakeFlickr_main", "FakeFlickr", "FakeFlickr", "T", 15,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "sdxl_inpaint")])
    for combo, n in ((("flux_1_dev", "flux_fill"), 13), (("flux_1_dev", "sdxl_inpaint"), 13),
                     (("sd_3_5_large", "flux_fill"), 12), (("sd_3_5_large", "sdxl_inpaint"), 12)):
        add(f"M3_FakeFlickr_main_E_{combo[0]}_{combo[1]}", M3, "FakeFlickr", "M3_FakeFlickr_main",
            "FakeFlickr", "FakeFlickr", "E", n,
            filters=[("meta.base", combo[0]), ("meta.editor", combo[1])])
    # AutoSplice strict-unusable substitution: FakeFlickr R20/T30
    sub_note = "AutoSplice fully excluded after strict union of direct history + SFT candidate train/val (only 1 base remains); replaced by FakeFlickr unseen source groups (same module M3, R20/T30)."
    add("M3_AutoSplice_sub_R", M3, "AutoSplice", "M3_AutoSplice_news_substitute", "AutoSplice",
        "FakeFlickr", "R", 20, substitution=True, note=sub_note)
    add("M3_AutoSplice_sub_T_flux", M3, "AutoSplice", "M3_AutoSplice_news_substitute", "AutoSplice",
        "FakeFlickr", "T", 15, substitution=True,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "flux_fill")], note=sub_note)
    add("M3_AutoSplice_sub_T_sdxl", M3, "AutoSplice", "M3_AutoSplice_news_substitute", "AutoSplice",
        "FakeFlickr", "T", 15, substitution=True,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "sdxl_inpaint")], note=sub_note)
    # unseen generation G100
    add("M3_unseen_G_Chameleon", M3, "Chameleon", "M3_unseen_generation", "Chameleon", "Chameleon", "G", 50)
    add("M3_unseen_G_WildRF", M3, "WildRF", "M3_unseen_generation", "WildRF", "WildRF", "G", 30,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("M3_unseen_G_Synthbuster", M3, "Synthbuster/RAISE-1k", "M3_unseen_generation",
        "Synthbuster/RAISE-1k", "Synthbuster/RAISE-1k", "G", 10,
        filters=[("subsource", "Synthbuster_fake")],
        balance_key="meta.generator", balance_name="synth_generator")
    add("M3_unseen_G_AIGI", M3, "AIGI-Bench", "M3_unseen_generation", "AIGI-Bench", "AIGI-Bench", "G", 10)
    # E专项 100 = EditBench 60 + FakeFlickr 40
    add("M3_E_EditBench", M3, "EditBench", "M3_E_secondary", "EditBench", "EditBench", "E", 56,
        note="EditBench isolated pool has 60 source IDs; 4 (eb_gen_015_sawfish, eb_gen_025_dog, eb_gen_029_pig, eb_gen_114_three) were processed in editbench_verification_20261128 TruFor/agent verification and excluded; 4 E slots substituted by FakeFlickr E variants (E专项 total remains 100; E150 unchanged).")
    for combo, n in ((("flux_1_dev", "flux_fill"), 11), (("flux_1_dev", "sdxl_inpaint"), 11),
                     (("sd_3_5_large", "flux_fill"), 11), (("sd_3_5_large", "sdxl_inpaint"), 11)):
        add(f"M3_E_FakeFlickr_{combo[0]}_{combo[1]}", M3, "FakeFlickr", "M3_E_secondary",
            "FakeFlickr", "FakeFlickr", "E", n,
            filters=[("meta.base", combo[0]), ("meta.editor", combo[1])])
    # face 150
    add("M3_face_GAN_R", M3, "FFHQ-FM-GAN", "M3_face", "FFHQ-FM-GAN", "FFHQ-FM-GAN", "R", 60)
    add("M3_face_GAN_T", M3, "FFHQ-FM-GAN", "M3_face", "FFHQ-FM-GAN", "FFHQ-FM-GAN", "T", 50,
        balance_key="meta.edit_name", balance_name="ffhq_edit")
    add("M3_face_Diff_T", M3, "FFHQ-FM-Diffusion", "M3_face", "FFHQ-FM-Diffusion", "FFHQ-FM-Diffusion", "T", 20)
    add("M3_face_OF_T", M3, "OpenForensics", "M3_face", "OpenForensics", "OpenForensics", "T", 20)
    # docs 150
    add("M3_docs_AIForge_R", M3, "AIForge-Doc-v2", "M3_docs", "AIForge-Doc-v2", "AIForge-Doc-v2", "R", 60,
        balance_key="meta.language", balance_name="aiforge_lang")
    add("M3_docs_AIForge_T", M3, "AIForge-Doc-v2", "M3_docs", "AIForge-Doc-v2", "AIForge-Doc-v2", "T", 60,
        balance_key="meta.language", balance_name="aiforge_lang")
    add("M3_docs_DocTamper_T_Testing", M3, "DocTamper", "M3_docs", "DocTamper", "DocTamper", "T", 15,
        filters=[("meta.split", "Testing")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    add("M3_docs_DocTamper_T_SCD", M3, "DocTamper", "M3_docs", "DocTamper", "DocTamper", "T", 10,
        filters=[("meta.split", "SCD")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    add("M3_docs_DocTamper_T_FCD", M3, "DocTamper", "M3_docs", "DocTamper", "DocTamper", "T", 5,
        filters=[("meta.split", "FCD")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    # network 100
    for plat, n in (("facebook", 8), ("twitter", 10), ("reddit", 22)):
        add(f"M3_network_WildRF_R_{plat}", M3, "WildRF", "M3_network", "WildRF", "WildRF", "R", n,
            filters=[("meta.platform", plat)])
    for plat, n in (("facebook", 10), ("twitter", 16), ("reddit", 34)):
        add(f"M3_network_WildRF_G_{plat}", M3, "WildRF", "M3_network", "WildRF", "WildRF", "G", n,
            filters=[("meta.platform", plat)])
    # hard real 100
    add("M3_hard_R_Korus", M3, "Korus", "M3_hard_real", "Korus", "Korus", "R", 20,
        balance_key="meta.camera", balance_name="korus_camera")
    add("M3_hard_R_IMD2020", M3, "IMD2020", "M3_hard_real", "IMD2020", "IMD2020", "R", 20)
    add("M3_hard_R_CoCoGlide", M3, "CoCoGlide", "M3_hard_real", "CoCoGlide", "CoCoGlide", "R", 20)
    add("M3_hard_R_RAISE", M3, "Synthbuster/RAISE-1k", "M3_hard_real", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "R", 20, filters=[("subsource", "RAISE-1k_real")])
    add("M3_hard_R_WildRF", M3, "WildRF", "M3_hard_real", "WildRF", "WildRF", "R", 10,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("M3_hard_R_Chameleon", M3, "Chameleon", "M3_hard_real", "Chameleon", "Chameleon", "R", 10)
    # unseen source extension 100
    add("M3_unseen_ext_R_Chameleon", M3, "Chameleon", "M3_unseen_ext", "Chameleon", "Chameleon", "R", 20)
    add("M3_unseen_ext_R_WildRF", M3, "WildRF", "M3_unseen_ext", "WildRF", "WildRF", "R", 10,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("M3_unseen_ext_R_RAISE", M3, "Synthbuster/RAISE-1k", "M3_unseen_ext", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "R", 10, filters=[("subsource", "RAISE-1k_real")])
    add("M3_unseen_ext_T_CoCoGlide", M3, "CoCoGlide", "M3_unseen_ext", "CoCoGlide", "CoCoGlide", "T", 30)
    add("M3_unseen_ext_T_Korus", M3, "Korus", "M3_unseen_ext", "Korus", "Korus", "T", 30,
        balance_key="meta.camera", balance_name="korus_camera")
    return sl


def reserve_slots():
    sl = []
    def add(*a, **k): k.setdefault("reserve", True); sl.append(S(*a, **k))
    M1 = "M1_whole_400"; M2 = "M2_local_600"; M3 = "M3_cross_1000"
    # M1 reserve 40 R20/G20
    add("RM1_Synth_R", M1, "Synthbuster/RAISE-1k", "reserve_M1", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "R", 4, filters=[("subsource", "RAISE-1k_real")])
    add("RM1_Synth_G", M1, "Synthbuster/RAISE-1k", "reserve_M1", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "G", 4, filters=[("subsource", "Synthbuster_fake")],
        balance_key="meta.generator", balance_name="synth_generator")
    add("RM1_Chameleon_R", M1, "Chameleon", "reserve_M1", "Chameleon", "Chameleon", "R", 4)
    add("RM1_Chameleon_G", M1, "Chameleon", "reserve_M1", "Chameleon", "Chameleon", "G", 5)
    add("RM1_AIGI_R", M1, "AIGI-Bench", "reserve_M1", "AIGI-Bench", "AIGI-Bench", "R", 4)
    add("RM1_AIGI_G", M1, "AIGI-Bench", "reserve_M1", "AIGI-Bench", "AIGI-Bench", "G", 4)
    add("RM1_WildRF_R", M1, "WildRF", "reserve_M1", "WildRF", "WildRF", "R", 5,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("RM1_WildRF_G", M1, "WildRF", "reserve_M1", "WildRF", "WildRF", "G", 5,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("RM1_GenImage_sub_R", M1, "GenImage", "reserve_M1_GenImage_substitute", "GenImage",
        "WildRF", "R", 3, substitution=True,
        note="GenImage strict pool has 47/47 used by formal; reserve R3 substituted with WildRF unseen source groups.")
    add("RM1_GenImage_sub_G", M1, "GenImage", "reserve_M1_GenImage_substitute", "GenImage",
        "WildRF", "G", 2, substitution=True,
        note="GenImage strict pool has 47/47 used by formal; reserve G2 substituted with WildRF unseen source groups.")
    # M2 reserve 60 R25/T35
    add("RM2_Columbia_R", M2, "Columbia", "reserve_M2", "Columbia", "Columbia", "R", 3)
    add("RM2_Columbia_T", M2, "Columbia", "reserve_M2", "Columbia", "Columbia", "T", 3)
    add("RM2_CASIA_R", M2, "CASIA", "reserve_M2", "CASIA", "CASIA", "R", 3)
    add("RM2_CASIA_T_CM", M2, "CASIA", "reserve_M2", "CASIA", "CASIA", "T", 3,
        filters=[("meta.operation", "copy_move")], balance_key="meta.base_primary",
        balance_name="casia_primary")
    add("RM2_CASIA_T_Sp", M2, "CASIA", "reserve_M2", "CASIA", "CASIA", "T", 2,
        filters=[("meta.operation", "splicing")], balance_key="meta.base_primary",
        balance_name="casia_primary")
    add("RM2_COVERAGE_R", M2, "COVERAGE", "reserve_M2", "COVERAGE", "COVERAGE", "R", 2)
    add("RM2_COVERAGE_T", M2, "COVERAGE", "reserve_M2", "COVERAGE", "COVERAGE", "T", 4)
    add("RM2_Korus_R", M2, "Korus", "reserve_M2", "Korus", "Korus", "R", 4,
        balance_key="meta.camera", balance_name="korus_camera")
    add("RM2_Korus_T", M2, "Korus", "reserve_M2", "Korus", "Korus", "T", 5,
        balance_key="meta.camera", balance_name="korus_camera")
    add("RM2_IMD2020_R", M2, "IMD2020", "reserve_M2", "IMD2020", "IMD2020", "R", 6)
    add("RM2_OpenForensics_R_sub", M2, "OpenForensics", "reserve_M2_OpenForensics_R_substitute",
        "OpenForensics", "IMD2020", "R", 1, substitution=True,
        note="OpenForensics Val has only 9 Real-only images, all used by formal M2 R9; reserve R1 substituted with IMD2020 unseen original base.")
    add("RM2_IMD2020_T", M2, "IMD2020", "reserve_M2", "IMD2020", "IMD2020", "T", 5)
    add("RM2_CoCoGlide_R", M2, "CoCoGlide", "reserve_M2", "CoCoGlide", "CoCoGlide", "R", 6)
    add("RM2_CoCoGlide_T", M2, "CoCoGlide", "reserve_M2", "CoCoGlide", "CoCoGlide", "T", 6)
    add("RM2_OpenForensics_T", M2, "OpenForensics", "reserve_M2", "OpenForensics", "OpenForensics", "T", 7)
    # M3 reserve 100 R35/G20/T30/E15
    add("RM3_FakeFlickr_R", M3, "FakeFlickr", "reserve_M3", "FakeFlickr", "FakeFlickr", "R", 5)
    add("RM3_FakeFlickr_G_flux", M3, "FakeFlickr", "reserve_M3", "FakeFlickr", "FakeFlickr", "G", 3,
        filters=[("meta.base", "flux_1_dev"), ("meta.editor", "none")])
    add("RM3_FakeFlickr_G_sd", M3, "FakeFlickr", "reserve_M3", "FakeFlickr", "FakeFlickr", "G", 2,
        filters=[("meta.base", "sd_3_5_large"), ("meta.editor", "none")])
    add("RM3_FakeFlickr_T_flux", M3, "FakeFlickr", "reserve_M3", "FakeFlickr", "FakeFlickr", "T", 3,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "flux_fill")])
    add("RM3_FakeFlickr_T_sdxl", M3, "FakeFlickr", "reserve_M3", "FakeFlickr", "FakeFlickr", "T", 2,
        filters=[("meta.base", "real_rescaled"), ("meta.editor", "sdxl_inpaint")])
    for combo, n in ((("flux_1_dev", "flux_fill"), 4), (("flux_1_dev", "sdxl_inpaint"), 4),
                     (("sd_3_5_large", "flux_fill"), 4), (("sd_3_5_large", "sdxl_inpaint"), 3)):
        add(f"RM3_FakeFlickr_E_{combo[0]}_{combo[1]}", M3, "FakeFlickr", "reserve_M3",
            "FakeFlickr", "FakeFlickr", "E", n,
            filters=[("meta.base", combo[0]), ("meta.editor", combo[1])])
    add("RM3_Synth_R_RAISE", M3, "Synthbuster/RAISE-1k", "reserve_M3", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "R", 4, filters=[("subsource", "RAISE-1k_real")])
    add("RM3_Synth_G", M3, "Synthbuster/RAISE-1k", "reserve_M3", "Synthbuster/RAISE-1k",
        "Synthbuster/RAISE-1k", "G", 1, filters=[("subsource", "Synthbuster_fake")],
        balance_key="meta.generator", balance_name="synth_generator")
    add("RM3_Chameleon_R", M3, "Chameleon", "reserve_M3", "Chameleon", "Chameleon", "R", 4)
    add("RM3_Chameleon_G", M3, "Chameleon", "reserve_M3", "Chameleon", "Chameleon", "G", 6)
    add("RM3_WildRF_R", M3, "WildRF", "reserve_M3", "WildRF", "WildRF", "R", 4,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("RM3_WildRF_G", M3, "WildRF", "reserve_M3", "WildRF", "WildRF", "G", 7,
        balance_key="meta.platform", balance_name="wildrf_platform")
    add("RM3_AIGI_G", M3, "AIGI-Bench", "reserve_M3", "AIGI-Bench", "AIGI-Bench", "G", 1)
    add("RM3_FFHQ_GAN_R", M3, "FFHQ-FM-GAN", "reserve_M3", "FFHQ-FM-GAN", "FFHQ-FM-GAN", "R", 6)
    add("RM3_FFHQ_GAN_T", M3, "FFHQ-FM-GAN", "reserve_M3", "FFHQ-FM-GAN", "FFHQ-FM-GAN", "T", 5,
        balance_key="meta.edit_name", balance_name="ffhq_edit")
    add("RM3_FFHQ_Diff_T", M3, "FFHQ-FM-Diffusion", "reserve_M3", "FFHQ-FM-Diffusion", "FFHQ-FM-Diffusion", "T", 2)
    add("RM3_OF_T", M3, "OpenForensics", "reserve_M3", "OpenForensics", "OpenForensics", "T", 2)
    add("RM3_AIForge_R", M3, "AIForge-Doc-v2", "reserve_M3", "AIForge-Doc-v2", "AIForge-Doc-v2", "R", 6,
        balance_key="meta.language", balance_name="aiforge_lang")
    add("RM3_AIForge_T", M3, "AIForge-Doc-v2", "reserve_M3", "AIForge-Doc-v2", "AIForge-Doc-v2", "T", 6,
        balance_key="meta.language", balance_name="aiforge_lang")
    add("RM3_DocTamper_T_Testing", M3, "DocTamper", "reserve_M3", "DocTamper", "DocTamper", "T", 2,
        filters=[("meta.split", "Testing")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    add("RM3_DocTamper_T_SCD", M3, "DocTamper", "reserve_M3", "DocTamper", "DocTamper", "T", 1,
        filters=[("meta.split", "SCD")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    add("RM3_DocTamper_T_FCD", M3, "DocTamper", "reserve_M3", "DocTamper", "DocTamper", "T", 1,
        filters=[("meta.split", "FCD")], balance_key="meta.mask_area_bin",
        balance_name="doctamper_area")
    add("RM3_Korus_R", M3, "Korus", "reserve_M3", "Korus", "Korus", "R", 2,
        balance_key="meta.camera", balance_name="korus_camera")
    add("RM3_Korus_T", M3, "Korus", "reserve_M3", "Korus", "Korus", "T", 3,
        balance_key="meta.camera", balance_name="korus_camera")
    add("RM3_IMD2020_R", M3, "IMD2020", "reserve_M3", "IMD2020", "IMD2020", "R", 2)
    add("RM3_CoCoGlide_R", M3, "CoCoGlide", "reserve_M3", "CoCoGlide", "CoCoGlide", "R", 2)
    add("RM3_CoCoGlide_T", M3, "CoCoGlide", "reserve_M3", "CoCoGlide", "CoCoGlide", "T", 3)
    return sl


def get_filter_val(it, dotted):
    cur = it
    for p in dotted.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    return cur


def exclusive_groups(it):
    g = []
    if it.get("base_group"):
        g.append(it["base_group"])
    if it.get("dataset") == "CASIA" and it.get("truth_group") == "T" and it.get("donor_group"):
        g.append(it["donor_group"])
    if not g:
        g = [it.get("source_key") or it.get("candidate_id")]
    return g


def prepare_pools():
    pools = collections.defaultdict(list)
    all_items = []
    for p in sorted(POOLS.glob("*.json")):
        d = jload(p)
        for it in d["items"]:
            it["exclusive_groups"] = exclusive_groups(it)
            all_items.append(it)
            pools[it["dataset"]].append(it)
    # derived fields: DocTamper mask area bins per split
    dt = pools.get("DocTamper", [])
    by_split = collections.defaultdict(list)
    for it in dt:
        by_split[it["meta"]["split"]].append(it["meta"]["mask_area_ratio"])
    thr = {}
    for sp, arr in by_split.items():
        s = sorted(arr)
        q1 = s[len(s) // 3]
        q2 = s[(2 * len(s)) // 3]
        thr[sp] = (q1, q2)
        for it in dt:
            if it["meta"]["split"] == sp:
                a = it["meta"]["mask_area_ratio"]
                it["meta"]["mask_area_bin"] = "small" if a <= q1 else ("medium" if a <= q2 else "large")
    return pools, thr


def select_slot(slot, items, used_groups, targets, balance_used, rng, blacklist=None):
    allowed = []
    for it in items:
        if blacklist and it["candidate_id"] in blacklist:
            continue
        if it["dataset"] != slot["dataset"] or it["truth_group"] != slot["truth_group"]:
            continue
        ok = True
        for k, v in slot["filters"]:
            if get_filter_val(it, k) != v:
                ok = False
                break
        if not ok:
            continue
        if slot["pred"] and not slot["pred"](it):
            continue
        if any(g in used_groups for g in it["exclusive_groups"]):
            continue
        allowed.append(it)
    n = slot["count"]
    if len(allowed) < n:
        raise RuntimeError(
            f"slot {slot['slot']} insufficient eligible items: {len(allowed)} < {n} "
            f"(dataset={slot['dataset']} truth={slot['truth_group']} filters={slot['filters']})")
    # deterministic shuffle inside buckets
    buckets = collections.defaultdict(list)
    for it in allowed:
        cls = it["content_class"]
        bkey = get_filter_val(it, slot["balance_key"]) if slot["balance_key"] else "__none__"
        buckets[(cls, bkey)].append(it)
    for key in buckets:
        rng.shuffle(buckets[key])
    picked = []
    truth = slot["truth_group"]
    bname = slot["balance_name"] or slot["slot"]
    while len(picked) < n:
        best = None
        best_score = None
        for (cls, bkey), lst in list(buckets.items()):
            # lazily drop items whose groups became used
            while lst and any(g in used_groups for g in lst[0]["exclusive_groups"]):
                lst.pop(0)
            if not lst:
                continue
            rem = targets[truth].get(cls, 0)
            score = (1_000_000 if rem > 0 else 0) + rem * 1000
            key_used = 0
            if slot["balance_key"]:
                key_used = balance_used[(bname, bkey)]
                score -= key_used * 1.0
            # slight deterministic tiebreak
            tb = rng.random()
            if best_score is None or score > best_score + 1e-9 or (
                    abs(score - best_score) <= 1e-9 and tb > best[0]):
                best_score = score
                best = (tb, (cls, bkey), lst)
        if best is None:
            raise RuntimeError(f"slot {slot['slot']} ran out of available items after {len(picked)}/{n}")
        tb, (cls, bkey), lst = best
        it = lst.pop(0)
        if any(g in used_groups for g in it["exclusive_groups"]):
            continue
        picked.append(it)
        for g in it["exclusive_groups"]:
            used_groups.add(g)
        if slot["balance_key"]:
            balance_used[(bname, bkey)] += 1
        if targets[truth].get(cls, 0) > 0:
            targets[truth][cls] -= 1
    out = []
    for idx, it in enumerate(picked, start=1):
        rec = dict(it)
        rec["selection_slot"] = slot["slot"]
        rec["module"] = slot["module"]
        rec["quota_row"] = slot["quota_row"]
        rec["subquota"] = slot["subquota"]
        rec["planned_dataset"] = slot["planned_dataset"]
        rec["planned_truth"] = slot["planned_truth"]
        rec["substitution"] = slot["substitution"]
        rec["substitution_note"] = slot["note"]
        rec["reserve"] = slot["reserve"]
        rec["slot_pick_order"] = idx
        rec["original_quota_dataset"] = slot["planned_dataset"]
        out.append(rec)
    return out


def validate_slots(slots, expected_total, expected_module_counts, expected_truth_counts,
                   expected_module_truth=None):
    total = sum(s["count"] for s in slots)
    assert total == expected_total, (total, expected_total)
    mod = collections.Counter()
    mod_truth = collections.Counter()
    truth = collections.Counter()
    for s in slots:
        mod[s["module"]] += s["count"]
        mod_truth[(s["module"], s["truth_group"])] += s["count"]
        truth[s["truth_group"]] += s["count"]
    for m, (tot, tc) in MODULE_TARGETS.items():
        m_tot = expected_module_counts.get(m, tot)
        assert mod[m] == m_tot, (m, mod[m], m_tot)
        want_tc = tc if expected_module_truth is None else expected_module_truth[m]
        for k, v in want_tc.items():
            assert mod_truth[(m, k)] == v, (m, k, mod_truth[(m, k)], v)
    for k, v in expected_truth_counts.items():
        assert truth[k] == v, (k, truth[k], v)


def main() -> int:
    pools, dt_thr = prepare_pools()
    fsl = formal_slots()
    rsl = reserve_slots()
    validate_slots(fsl, 2000, {m: tot for m, (tot, _) in MODULE_TARGETS.items()},
                   {"R": 800, "G": 400, "T": 650, "E": 150},
                   {m: tc for m, (_, tc) in MODULE_TARGETS.items()})
    validate_slots(rsl, 200, {"M1_whole_400": 40, "M2_local_600": 60, "M3_cross_1000": 100},
                   {"R": 80, "G": 40, "T": 65, "E": 15},
                   {"M1_whole_400": {"R": 20, "G": 20}, "M2_local_600": {"R": 25, "T": 35},
                    "M3_cross_1000": {"R": 35, "G": 20, "T": 30, "E": 15}})
    print("slot definitions validated; DocTamper area thresholds", dt_thr)
    # Order formal slots to protect tight/shared pools and exact-content pools first:
    order_priority = [
        "M1_GenImage", "Synthbuster", "CASIA", "COVERAGE", "FFHQ-FM-Diffusion",
        "FFHQ-FM-GAN", "AIForge", "DocTamper", "OpenForensics", "EditBench",
        "FakeFlickr", "Korus", "IMD2020", "CoCoGlide", "WildRF", "AIGI-Bench",
        "Chameleon", "M3_AutoSplice", "M3_unseen_G", "M3_E_", "M3_face",
        "M3_docs", "M3_network", "M3_hard_R", "M3_unseen_ext",
    ]
    def prio(s):
        for i, key in enumerate(order_priority):
            if key in s["slot"] or key in s["quota_row"]:
                return i
        return 999
    # within same priority keep declared order (stable sort)
    fsl_ordered = sorted(fsl, key=prio)
    rsl_ordered = sorted(rsl, key=prio)
    # targets
    formal_targets = {t: dict(v) for t, v in TARGETS.items()}
    # pre-select any fixed slot pools? normal selection
    used_groups = set()
    balance_used = collections.defaultdict(int)
    rng = random.Random(SEED)
    bl = jload(WORK / "selection_blacklist.json", {}) or {}
    blacklist = set(bl.get("candidate_ids", []))
    print(f"blacklist candidate_ids={len(blacklist)}", flush=True)
    formal_selected = []
    for s in fsl_ordered:
        items = pools.get(s["dataset"], [])
        picked = select_slot(s, items, used_groups, formal_targets, balance_used, rng, blacklist)
        formal_selected.extend(picked)
        print(f"[formal] {s['slot']}: {len(picked)}/{s['count']} used_groups={len(used_groups)}", flush=True)
    # validate formal counts
    assert len(formal_selected) == 2000, len(formal_selected)
    # reserve targets
    reserve_targets = derive_reserve_targets()
    reserve_selected = []
    for s in rsl_ordered:
        items = pools.get(s["dataset"], [])
        picked = select_slot(s, items, used_groups, reserve_targets, balance_used, rng, blacklist)
        reserve_selected.extend(picked)
        print(f"[reserve] {s['slot']}: {len(picked)}/{s['count']} used_groups={len(used_groups)}", flush=True)
    assert len(reserve_selected) == 200, len(reserve_selected)
    # checks
    for name, arr in (("formal", formal_selected), ("reserve", reserve_selected)):
        allg = []
        for it in arr:
            allg.extend(it["exclusive_groups"])
        assert len(allg) == len(set(allg)), f"{name} duplicate exclusive groups"
        assert len({it["candidate_id"] for it in arr}) == len(arr), f"{name} duplicate candidate_id"
    allg_f = [g for it in formal_selected for g in it["exclusive_groups"]]
    allg_r = [g for it in reserve_selected for g in it["exclusive_groups"]]
    assert not (set(allg_f) & set(allg_r)), "formal/reserve source overlap"
    # actual distribution
    def dist(arr):
        return {
            "n": len(arr),
            "module": dict(collections.Counter(it["module"] for it in arr)),
            "module_truth": {f"{m}/{t}": c for (m, t), c in collections.Counter(
                (it["module"], it["truth_group"]) for it in arr).items()},
            "truth": dict(collections.Counter(it["truth_group"] for it in arr)),
            "dataset": dict(collections.Counter(it["dataset"] for it in arr)),
            "dataset_truth": {f"{d}/{t}": c for (d, t), c in collections.Counter(
                (it["dataset"], it["truth_group"]) for it in arr).items()},
            "content": {f"{t}/{c}": n for (t, c), n in sorted(collections.Counter(
                (it["truth_group"], it["content_class"]) for it in arr).items())},
            "era": dict(collections.Counter(it["era_bin"] for it in arr)),
            "slot_counts": dict(collections.Counter(it["selection_slot"] for it in arr)),
        }
    summary = {
        "schema": "selection_draft_14200_2/1", "created_at": status_now(),
        "seed": SEED,
        "formal": formal_selected, "reserve": reserve_selected,
        "formal_targets": TARGETS, "reserve_targets": reserve_targets,
        "formal_dist": dist(formal_selected), "reserve_dist": dist(reserve_selected),
        "doc_tamper_area_thresholds": dt_thr,
        "used_group_count": len(used_groups),
        "blacklist_applied": sorted(blacklist),
        "slot_notes": [s for s in (fsl + rsl) if s["note"]],
        "reserve_substitutions": [
            {"planned_dataset": "EditBench", "planned_truth": "E", "count": 6,
             "actual_dataset": "FakeFlickr",
             "reason": "EditBench isolated pool has 60 source IDs, all 60 consumed by formal E secondary; no isolated source remains for reserve, E reserve 15 provided by FakeFlickr (10% share for EditBench substituted)."},
        ],
    }
    jwrite(WORK / "selection_raw.json", summary)
    jwrite(EXP / "analysis/stage2_selection_summary.json", {
        "schema": "stage2_selection_summary/1", "created_at": status_now(),
        "formal": summary["formal_dist"], "reserve": summary["reserve_dist"],
        "targets": TARGETS, "reserve_targets": reserve_targets,
        "slot_count_formal": len(fsl), "slot_count_reserve": len(rsl),
        "used_group_count": len(used_groups),
        "slot_notes": summary["slot_notes"],
        "reserve_substitutions": summary["reserve_substitutions"],
    })
    print(json.dumps({
        "formal": summary["formal_dist"]["dataset"],
        "formal_truth": summary["formal_dist"]["truth"],
        "reserve": summary["reserve_dist"]["dataset"],
        "reserve_truth": summary["reserve_dist"]["truth"],
        "content_formal": summary["formal_dist"]["content"],
        "era_formal": summary["formal_dist"]["era"],
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
