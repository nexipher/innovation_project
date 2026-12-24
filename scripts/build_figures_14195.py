#!/usr/bin/env python3
"""§14.195 static figures (validated default categorical palette, sequential blue ramp)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M

OUT = M.OUT
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
BLUE = "#257de0"; ORANGE = "#f47230"; AQUA = "#00b894"; YELLOW = "#f2a600"
TEXT = "#191919"; SUB = "#666666"; GRID = "#dddddd"; NEUTRAL = "#efefef"
SEQ = LinearSegmentedColormap.from_list("seq_blue", ["#f7fbff", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#888888", "axes.labelcolor": TEXT,
                     "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT,
                     "axes.titlesize": 11, "axes.titleweight": "bold", "figure.facecolor": "white",
                     "axes.facecolor": "white", "savefig.facecolor": "white"})


def rows(name):
    p = OUT / name
    if not p.exists(): return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def f(v):
    try: return float(v)
    except Exception: return None


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)


def fig_dataset_composition(manifest):
    labeled = [s for s in manifest if s["eligible_labeled"]]
    counts = defaultdict(lambda: [0, 0])
    for s in labeled:
        counts[s["dataset"]][0 if s["edited"] else 1] += 1
    names = sorted(counts, key=lambda k: sum(counts[k]))
    ed = [counts[n][0] for n in names]; un = [counts[n][1] for n in names]
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    y = np.arange(len(names))
    ax.barh(y, ed, color=BLUE, height=0.62, label="edited (local Tampered)")
    ax.barh(y, un, left=np.array(ed) + 2, color=ORANGE, height=0.62, label="unedited (Not tampered)")
    for i, n in enumerate(names):
        ax.text(ed[i] + un[i] + 2, i, f"{ed[i]}+{un[i]}", va="center", fontsize=8, color=SUB)
    ax.set_yticks(y); ax.set_yticklabels(names)
    ax.set_xlabel("labeled images (n=336; 4 CORD unlabeled observation excluded)")
    ax.set_title("Cohort composition: unique 60+200+80 images, no exact SHA/source overlap")
    ax.legend(frameon=False, loc="lower right"); clean(ax)
    fig.tight_layout(); fig.savefig(FIG / "fig01_dataset_composition.png", dpi=170); plt.close(fig)


def _matrix_pivot(matrix, view, value):
    rows_ = [r for r in matrix if r["view"] == view]
    rb = M.band_labels(M.RESPONSE_BANDS); lb = M.band_labels(M.RELIABILITY_BANDS)
    # order as rows response descending for display; columns reliability ascending
    data = np.full((len(rb), len(lb)), np.nan)
    annot = [["" for _ in lb] for _ in rb]
    nr = [["" for _ in lb] for _ in rb]
    for i, r in enumerate(rb):
        for j, l in enumerate(lb):
            row = next((x for x in rows_ if x["response_band"] == r and x["reliability_band"] == l), None)
            if row:
                n = int(row["n_candidates"])
                k = row.get("candidate_hit_k")
                den = row.get("candidate_hit_n")
                if value == "count":
                    data[i, j] = np.log10(1 + n) if n else np.nan
                    annot[i][j] = f"{n}"
                elif value == "hit":
                    if row.get("candidate_hit_rate_edited") not in (None, ""):
                        data[i, j] = float(row["candidate_hit_rate_edited"])
                        annot[i][j] = f"{float(row['candidate_hit_rate_edited']):.2f}\n{k}/{den}"
                    else:
                        annot[i][j] = "n/a"
                elif value == "miou":
                    if row.get("mean_mask_iou_gt") not in (None, ""):
                        data[i, j] = float(row["mean_mask_iou_gt"])
                        annot[i][j] = f"{data[i,j]:.2f}"
                    else: annot[i][j] = "—"
                elif value == "adopt":
                    if row.get("mllm_available_candidates") not in (None, "0", ""):
                        if row.get("mllm_adoption_rate") not in (None, ""):
                            data[i, j] = float(row["mllm_adoption_rate"])
                            annot[i][j] = f"{float(row['mllm_adoption_rate']):.2f}\nn={row['mllm_available_candidates']}"
                        else: annot[i][j] = "n/a"
                    else: annot[i][j] = "no delivered"
                elif value == "correct_adopt":
                    if row.get("mllm_available_candidates") not in (None, "0", ""):
                        if row.get("mllm_correct_adoption_rate") not in (None, ""):
                            data[i, j] = float(row["mllm_correct_adoption_rate"])
                            annot[i][j] = f"{float(row['mllm_correct_adoption_rate']):.2f}\nn={row['mllm_available_candidates']}"
                        else: annot[i][j] = "n/a"
                    else: annot[i][j] = "no delivered"
    return data, annot, rb, lb


def fig_trufor_matrices(matrix):
    views = [("all_raw_components", "count", "Candidate count (log color; label n)"),
             ("all_raw_components", "hit", "Edited candidate hit rate (bbox IoU≥0.1; k/n)"),
             ("all_raw_components", "miou", "Mean mask IoU vs GT (edited candidates)")]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    for ax, (v, val, title) in zip(axes, views):
        data, annot, rb, lb = _matrix_pivot(matrix, v, val)
        im = ax.imshow(data, cmap=SEQ, vmin=0, vmax=1 if val != "count" else np.nanmax(data), aspect="auto")
        ax.set_xticks(range(len(lb))); ax.set_xticklabels(lb, rotation=30, ha="right")
        ax.set_yticks(range(len(rb))); ax.set_yticklabels(rb)
        ax.set_xlabel("reliability band (same-region mean conf)"); ax.set_ylabel("response band (component mean map)")
        ax.set_title(title, fontsize=9)
        for i in range(len(rb)):
            for j in range(len(lb)):
                txt = annot[i][j]
                if txt:
                    ax.text(j, i, txt, ha="center", va="center", fontsize=6.5,
                            color="white" if (not np.isnan(data[i,j]) and data[i,j] > (0.62 if val != "count" else np.nanmax(data)*0.68)) else TEXT)
        ax.set_xticks(np.arange(-.5, len(lb), 1), minor=True); ax.set_yticks(np.arange(-.5, len(rb), 1), minor=True)
        ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="minor", length=0)
    fig.suptitle("TruFor raw candidate response × reliability matrix (combined336 labeled; structural <0.5 response bin empty)", fontsize=12, fontweight="bold")
    fig.colorbar(im, ax=axes[-1], fraction=0.04, pad=0.03)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(FIG / "fig02_trufor_response_reliability_matrix.png", dpi=170); plt.close(fig)
    # delivered primary adoption heatmaps
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4))
    for ax, (v, val, title) in zip(axes, [("delivered_primary", "adopt", "MLLM adoption rate of delivered TruFor components"),
                                          ("delivered_primary", "correct_adopt", "MLLM correct adoption rate (adopted & hit GT & edited)")]):
        data, annot, rb, lb = _matrix_pivot(matrix, v, val)
        im = ax.imshow(data, cmap=SEQ, vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(lb))); ax.set_xticklabels(lb, rotation=30, ha="right")
        ax.set_yticks(range(len(rb))); ax.set_yticklabels(rb)
        ax.set_xlabel("reliability band"); ax.set_ylabel("response band"); ax.set_title(title, fontsize=9)
        for i in range(len(rb)):
            for j in range(len(lb)):
                txt = annot[i][j]
                if txt:
                    ax.text(j, i, txt, ha="center", va="center", fontsize=6.5,
                            color="white" if (not np.isnan(data[i,j]) and data[i,j] > 0.62) else TEXT)
        ax.set_xticks(np.arange(-.5, len(lb), 1), minor=True); ax.set_yticks(np.arange(-.5, len(rb), 1), minor=True)
        ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="minor", length=0)
    fig.suptitle("TruFor delivered candidates in primary Agent arms (A1Fix60+B1 primary76) — sparse; offline GT only for scoring", fontsize=11, fontweight="bold")
    fig.colorbar(im, ax=axes[-1], fraction=0.04, pad=0.03)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(FIG / "fig03_trufor_mllm_adoption_matrix.png", dpi=170); plt.close(fig)


def fig_trufor_score_bands():
    rows_ = [r for r in rows("trufor_image_band_summary.csv") if r["scope"] == "combined336"]
    mats = [r.get("score_band") for r in rows_]
    x = np.arange(len(rows_))
    ed = [(f(r.get("edited_n")) or 0) / max(1, f(r.get("n")) or 1) for r in rows_]
    hit = [f(r.get("top1_candidate_hit_rate_edited")) or 0 for r in rows_]
    miou = [f(r.get("mean_best_candidate_mask_iou_edited")) or 0 for r in rows_]
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.2))
    ax = axes[0]
    w = 0.38
    ax.bar(x - w / 2, ed, width=w, color=BLUE, label="edited fraction")
    ax.bar(x + w / 2, hit, width=w, color=ORANGE, label="TruFor top1 hit rate (edited)")
    for i, r in enumerate(rows_):
        ax.text(i, max(ed[i], hit[i]) + 0.03, f"n={r['n']}", ha="center", fontsize=7, color=SUB)
    ax.set_xticks(x); ax.set_xticklabels(mats, rotation=30, ha="right")
    ax.set_ylim(0, 1.12); ax.set_ylabel("rate"); ax.set_title("TruFor image-level score band vs edited/localization", fontsize=9)
    ax.legend(frameon=False, fontsize=7); clean(ax)
    ax = axes[1]
    ax.plot(x, miou, color=AQUA, marker="o", linewidth=2, markersize=6, label="mean best candidate mask IoU (edited)")
    for i, r in enumerate(rows_):
        ax.text(i, miou[i] + 0.035, f"{miou[i]:.2f}", ha="center", fontsize=7, color=SUB)
    ax.set_xticks(x); ax.set_xticklabels(mats, rotation=30, ha="right")
    ax.set_ylim(0, max(0.8, max(miou) + 0.12)); ax.set_ylabel("mask IoU vs GT"); ax.set_title("Localization quality by TruFor image-level score band", fontsize=9)
    ax.legend(frameon=False, fontsize=7); clean(ax)
    fig.suptitle("TruFor image-level score vs local evidence quality (combined336; top1 hit is bbox IoU≥0.1 on edited)", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(FIG / "fig04_trufor_score_bands.png", dpi=170); plt.close(fig)


def fig_threshold_pr():
    tr = [r for r in rows("trufor_threshold_sweep.csv") if r["scope"] == "combined336"]
    pm = [r for r in rows("pim_threshold_sweep.csv") if r["scope"] == "combined336"]
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    series = []
    # TruFor image score
    s = sorted([r for r in tr if r["rule_type"] == "trufor_image_score"], key=lambda r: f(r["recall"]))
    series.append(("TruFor image score (threshold scan)", BLUE, s, "o"))
    # joint rel>=0.60 across response
    s = sorted([r for r in tr if r["rule_type"] == "trufor_joint" and abs((f(r["reliability_threshold"]) or 0) - 0.60) < 1e-9], key=lambda r: f(r["recall"]))
    series.append(("TruFor joint response≥t, reliability≥0.60", ORANGE, s, "s"))
    # joint rel>=0.40
    s = sorted([r for r in tr if r["rule_type"] == "trufor_joint" and abs((f(r["reliability_threshold"]) or 0) - 0.40) < 1e-9], key=lambda r: f(r["recall"]))
    series.append(("TruFor joint response≥t, reliability≥0.40", AQUA, s, "^"))
    # PIM sweep
    s = sorted([r for r in pm], key=lambda r: f(r["recall"]))
    series.append(("PIM response≥t (0.50–0.95)", YELLOW, s, "D"))
    for name, color, sr, marker in series:
        ax.plot([f(r["recall"]) for r in sr], [f(r["precision"]) for r in sr], color=color, marker=marker, markersize=4.5, linewidth=1.8, label=name)
    # formal points
    for r, lab in [(next((r for r in tr if r["formal_current_rule"] == "True"), None), "TruFor formal 0.75/0.60"),
                   (next((r for r in pm if r["formal_current_rule"] == "True"), None), "PIM formal 0.90")]:
        if r:
            ax.scatter([f(r["recall"])], [f(r["precision"])], marker="X", s=90, color=TEXT, zorder=5)
            ax.annotate(lab, (f(r["recall"]), f(r["precision"])), xytext=(6, -12), textcoords="offset points", fontsize=7, color=TEXT)
    ax.set_xlabel("recall on edited images (combined336; n=124)"); ax.set_ylabel("precision (predicted local Tampered)")
    ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.02); ax.grid(color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    ax.set_title("Offline image-level Precision–Recall of threshold rules (combined336)", fontsize=10)
    ax.legend(frameon=False, fontsize=7, loc="lower left")
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig05_threshold_pr.png", dpi=170); plt.close(fig)
    # F1 scan heatmap for TruFor joint + PIM line
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    joint = [r for r in tr if r["rule_type"] == "trufor_joint"]
    rts = sorted({f(r["response_threshold"]) for r in joint}); cts = sorted({f(r["reliability_threshold"]) for r in joint})
    mat = np.full((len(rts), len(cts)), np.nan)
    for i, rt in enumerate(rts):
        for j, ct in enumerate(cts):
            rr = next((r for r in joint if f(r["response_threshold"]) == rt and f(r["reliability_threshold"]) == ct), None)
            if rr: mat[i, j] = f(rr["f1"])
    im = axes[0].imshow(mat, cmap=SEQ, aspect="auto", vmin=0, vmax=max(0.7, float(np.nanmax(mat))))
    axes[0].set_xticks(range(len(cts))); axes[0].set_xticklabels([f"{c:.2f}" for c in cts], rotation=30, ha="right")
    axes[0].set_yticks(range(len(rts))); axes[0].set_yticklabels([f"{r:.2f}" for r in rts])
    axes[0].set_xlabel("reliability threshold"); axes[0].set_ylabel("response threshold")
    axes[0].set_title("TruFor joint threshold sweep: F1 (combined336)", fontsize=9)
    for i in range(len(rts)):
        for j in range(len(cts)):
            if not np.isnan(mat[i,j]):
                axes[0].text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center", fontsize=6, color="white" if mat[i,j] > 0.45 else TEXT)
    axes[0].set_xticks(np.arange(-.5, len(cts), 1), minor=True); axes[0].set_yticks(np.arange(-.5, len(rts), 1), minor=True)
    axes[0].grid(which="minor", color="white", linewidth=1.5); axes[0].tick_params(which="minor", length=0)
    fig.colorbar(im, ax=axes[0], fraction=0.04, pad=0.03)
    axes[1].plot([f(r["response_threshold"]) for r in pm], [f(r["f1"]) for r in pm], color=BLUE, marker="o", linewidth=2)
    axes[1].plot([f(r["response_threshold"]) for r in pm], [f(r["precision"]) for r in pm], color=ORANGE, marker="s", linewidth=1.8, label="precision")
    axes[1].plot([f(r["response_threshold"]) for r in pm], [f(r["recall"]) for r in pm], color=AQUA, marker="^", linewidth=1.8, label="recall")
    axes[1].axvline(0.90, color=SUB, linestyle="--", linewidth=1)
    axes[1].text(0.905, 0.08, "formal 0.90", fontsize=7, color=SUB)
    axes[1].set_xlabel("PIM component mean-response threshold"); axes[1].set_ylabel("score")
    axes[1].set_title("PIM threshold sweep (combined336; extraction floor 0.5)", fontsize=9)
    axes[1].legend(frameon=False, fontsize=7); axes[1].grid(color=GRID, linewidth=0.8); axes[1].set_axisbelow(True)
    for sp in ("top", "right"): axes[1].spines[sp].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig06_threshold_scan.png", dpi=170); plt.close(fig)


def fig_pim_bins():
    rows_ = [r for r in rows("pim_response_band_summary.csv") if r["scope"] == "combined336"]
    x = np.arange(len(rows_))
    cnt = [int(r["n_candidates"]) for r in rows_]
    hit = [f(r.get("candidate_hit_rate_edited")) or 0 for r in rows_]
    miou = [f(r.get("mean_mask_iou_gt_edited")) or 0 for r in rows_]
    uned = [f(r.get("unedited_false_response_image_rate")) or 0 for r in rows_]
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.0))
    axes[0].bar(x, cnt, color=BLUE)
    for i, v in enumerate(cnt): axes[0].text(i, v + max(cnt) * 0.02, str(v), ha="center", fontsize=7, color=SUB)
    axes[0].set_xticks(x); axes[0].set_xticklabels([r["response_band"] for r in rows_], rotation=30, ha="right")
    axes[0].set_title("PIM candidate count by response band", fontsize=9); axes[0].set_ylabel("candidates"); clean(axes[0])
    axes[1].bar(x, hit, color=ORANGE)
    for i, r in enumerate(rows_):
        axes[1].text(i, hit[i] + 0.025, f"{r['candidate_hit_k']}/{r['candidate_hit_n']}", ha="center", fontsize=6.5, color=SUB)
    axes[1].set_xticks(x); axes[1].set_xticklabels([r["response_band"] for r in rows_], rotation=30, ha="right")
    axes[1].set_ylim(0, 1.12); axes[1].set_title("Edited candidate hit rate (bbox IoU≥0.1)", fontsize=9); axes[1].set_ylabel("rate"); clean(axes[1])
    axes[2].plot(x, miou, color=AQUA, marker="o", linewidth=2, label="mean mask IoU")
    axes[2].plot(x, uned, color=YELLOW, marker="s", linewidth=1.8, label="unedited false-response rate")
    axes[2].set_xticks(x); axes[2].set_xticklabels([r["response_band"] for r in rows_], rotation=30, ha="right")
    axes[2].set_ylim(0, max(0.85, max(miou + uned) + 0.12)); axes[2].set_title("Localization & false-response vs PIM response", fontsize=9)
    axes[2].legend(frameon=False, fontsize=7); clean(axes[2])
    fig.suptitle("PIM response-band quality (combined336; <0.5 structurally empty because candidate extraction is map≥0.5)", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig07_pim_response_bins.png", dpi=170); plt.close(fig)


def fig_pim_features_incremental():
    feat = json.load(open(OUT / "pim_feature_analysis.json"))
    aucs = feat["candidate_level_hit_auroc_edited_components"]["auroc"]
    items = sorted([(k, v["auroc"]) for k, v in aucs.items() if v.get("auroc") is not None], key=lambda x: x[1])
    inc = rows("pim_incremental_value.csv")
    counts = Counter(r["pim_incremental_class"] for r in inc if r["eligible_labeled"] == "True")
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))
    names = [k for k, _ in items]; vals = [v for _, v in items]
    axes[0].hlines(range(len(names)), 0.5, vals, color=GRID, linewidth=1.5)
    axes[0].scatter(vals, range(len(names)), color=BLUE, s=36, zorder=3)
    for i, v in enumerate(vals): axes[0].text(v + 0.015, i, f"{v:.3f}", va="center", fontsize=7, color=SUB)
    axes[0].set_yticks(range(len(names))); axes[0].set_yticklabels(names, fontsize=8)
    axes[0].set_xlim(0.25, 1.05); axes[0].set_xlabel("AUROC (candidate hit vs miss, edited components n=624, hits=90)")
    axes[0].set_title("PIM derived features vs candidate localization hit", fontsize=9); clean(axes[0])
    cnames = sorted(counts, key=lambda k: counts[k])
    axes[1].barh(range(len(cnames)), [counts[k] for k in cnames], color=ORANGE, height=0.62)
    for i, k in enumerate(cnames):
        axes[1].text(counts[k] + 1.5, i, str(counts[k]), va="center", fontsize=7, color=SUB)
    axes[1].set_yticks(range(len(cnames))); axes[1].set_yticklabels(cnames, fontsize=7.5)
    axes[1].set_xlabel("samples (combined336 labeled)")
    axes[1].set_title("PIM incremental-value classes", fontsize=9); clean(axes[1])
    fig.suptitle("PIM: feature signal and incremental value relative to TruFor (exploratory offline, not calibrated probabilities)", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig08_pim_features_incremental.png", dpi=170); plt.close(fig)


def fig_dual_spatial():
    rows_ = rows("dual_expert_fusion_comparison.csv")
    rel = [r for r in rows_ if r["section"] == "spatial_relation_pairs"]
    scen = [r for r in rows_ if r["section"] == "dual_expert_scenarios"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    rel_sorted = sorted(rel, key=lambda r: int(r["n_pairs"]))
    axes[0].barh(range(len(rel_sorted)), [int(r["n_pairs"]) for r in rel_sorted], color=BLUE, height=0.62)
    for i, r in enumerate(rel_sorted):
        axes[0].text(int(r["n_pairs"]) + 150, i, f"{r['n_pairs']} pairs / {r['n_samples']} samples", va="center", fontsize=7, color=SUB)
    axes[0].set_yticks(range(len(rel_sorted))); axes[0].set_yticklabels([r["name"] for r in rel_sorted], fontsize=8)
    axes[0].set_xlabel("raw TruFor × PIM mask pairs (combined336 labeled)"); axes[0].set_title("Actual-mask spatial relation pairs", fontsize=9); clean(axes[0])
    scen_sorted = sorted(scen, key=lambda r: int(r["n_samples"]))
    y = np.arange(len(scen_sorted)); w = 0.36
    hit = [f(r.get("any_hit_rate_edited")) or 0 for r in scen_sorted]
    strong = [f(r.get("unedited_strong_response_rate")) or 0 for r in scen_sorted]
    axes[1].barh(y - w / 2, hit, height=w, color=ORANGE, label="edited any expert hit rate")
    axes[1].barh(y + w / 2, strong, height=w, color=AQUA, label="unedited strong-response rate")
    for i, r in enumerate(scen_sorted):
        axes[1].text(max(hit[i], strong[i]) + 0.02, i, f"n={r['n_samples']} (ed {r['edited_n']}/un {r['unedited_n']})", va="center", fontsize=6.5, color=SUB)
    axes[1].set_yticks(y); axes[1].set_yticklabels([r["name"] for r in scen_sorted], fontsize=7)
    axes[1].set_xlim(0, 1.35); axes[1].set_xlabel("rate (edited hit / unedited strong response)")
    axes[1].set_title("Dual-expert scenarios: hit vs false strong response", fontsize=9); axes[1].legend(frameon=False, fontsize=7, loc="lower right"); clean(axes[1])
    fig.suptitle("Dual-expert actual-mask spatial structure (descriptive, not statistically independent evidence)", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig09_dual_expert_spatial.png", dpi=170); plt.close(fig)


def fig_mllm():
    summ = json.load(open(OUT / "mllm_contribution_summary.json"))
    pt = summ["primary_combined_A1Fix60_plus_B1primary76"]["primary_type_counts"]
    order = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "N", "unclassified_missed_edit"]
    names = [k for k in order if k in pt]
    vals = [pt[k] for k in names]
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.4))
    axes[0].bar(range(len(names)), vals, color=BLUE)
    for i, v in enumerate(vals): axes[0].text(i, v + 0.8, str(v), ha="center", fontsize=7, color=SUB)
    axes[0].set_xticks(range(len(names))); axes[0].set_xticklabels(names, rotation=0)
    axes[0].set_xlabel("primary evidence-adoption type"); axes[0].set_ylabel("samples")
    axes[0].set_title("MLLM primary contribution types (A1Fix60+B1 primary76, n=136)", fontsize=9); clean(axes[0])
    arms = ["orig60_A1Fix", "orig60_A0_mainref", "cross80_B1_A1Fix", "cross80_B0_main"]
    labels = ["60 A1-Fix", "60 A0 main", "80 B1 A1-Fix", "80 B0 main"]
    local = [summ["arm_counts"][a]["local_label_correct_n"] / summ["arm_counts"][a]["n"] for a in arms]
    overall = [summ["arm_counts"][a]["overall_correct_n"] / summ["arm_counts"][a]["n"] for a in arms]
    x = np.arange(len(arms)); w = 0.36
    axes[1].bar(x - w / 2, local, width=w, color=ORANGE, label="local label correct")
    axes[1].bar(x + w / 2, overall, width=w, color=AQUA, label="overall correct")
    for i, a in enumerate(arms):
        axes[1].text(i, max(local[i], overall[i]) + 0.03, f"n={summ['arm_counts'][a]['n']}", ha="center", fontsize=7, color=SUB)
    axes[1].set_xticks(x); axes[1].set_xticklabels(labels, fontsize=8)
    axes[1].set_ylim(0, 1.08); axes[1].set_ylabel("rate"); axes[1].set_title("Paired Agent references (raw label accuracy)", fontsize=9)
    axes[1].legend(frameon=False, fontsize=7); clean(axes[1])
    fig.suptitle("MLLM actual contribution and paired references", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig10_mllm_contribution.png", dpi=170); plt.close(fig)
    # threshold dependence
    td = summ["threshold_dependence"]
    items = [
        ("strong candidate exists: local Tampered", td["strong_candidate_exists"]["local_tampered_rate"], td["strong_candidate_exists"]["n"]),
        ("no strong: local Tampered", td["no_strong_candidate"]["local_tampered_rate"], td["no_strong_candidate"]["n"]),
        ("strong hit GT: correct adoption", td["strong_candidate_hit_true_location"]["correct_adoption_rate"], td["strong_candidate_hit_true_location"]["n"]),
        ("strong hit GT: wrong reject", td["strong_candidate_hit_true_location"]["wrong_reject_rate_not_tampered_or_uncertain"], td["strong_candidate_hit_true_location"]["n"]),
        ("strong off GT: correct reject (Not)", td["strong_candidate_not_hit_gt"]["correct_reject_not_tampered_rate"], td["strong_candidate_not_hit_gt"]["n"]),
        ("strong off GT: wrong accept (Tampered)", td["strong_candidate_not_hit_gt"]["local_tampered_wrong_accept_n"] / max(1, td["strong_candidate_not_hit_gt"]["n"]), td["strong_candidate_not_hit_gt"]["n"]),
        ("non-strong hit GT: correct adoption", td["nonstrong_delivered_hit_gt"]["correct_adoption_rate"], td["nonstrong_delivered_hit_gt"]["n"]),
        ("non-strong no GT hit: wrong accept", td["nonstrong_delivered_no_hit_gt"]["wrong_accept_rate"], td["nonstrong_delivered_no_hit_gt"]["n"]),
    ]
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    y = np.arange(len(items))
    vals = [v or 0 for _, v, _ in items]
    colors = [BLUE, BLUE, ORANGE, ORANGE, AQUA, AQUA, "#6a4ce2", "#6a4ce2"]
    ax.barh(y, vals, color=colors, height=0.6)
    for i, (name, v, n) in enumerate(items):
        ax.text((v or 0) + 0.02, i, f"{(v or 0):.2f} (n={n})", va="center", fontsize=7, color=SUB)
    ax.set_yticks(y); ax.set_yticklabels([x[0] for x in items], fontsize=8)
    ax.set_xlim(0, 1.25); ax.set_xlabel("rate"); ax.set_title("MLLM threshold dependence (primary arms A1Fix60+B1 primary76, n=136)", fontsize=10)
    clean(ax); ax.invert_yaxis()
    fig.tight_layout(); fig.savefig(FIG / "fig11_mllm_threshold_dependence.png", dpi=170); plt.close(fig)


def fig_domain():
    rows_ = [r for r in rows("domain_summary.csv") if r["dimension"] == "dataset"]
    rows_ = [r for r in rows_ if (f(r.get("edited_n")) or 0) > 0]
    rows_.sort(key=lambda r: f(r["edited_n"]) or 0)
    y = np.arange(len(rows_)); w = 0.26
    th = [sum(1 for _ in range(int(r["trufor_hit_edited_n"]))) / max(1, int(r["edited_n"])) for r in rows_]
    ph = [int(r["pim_hit_edited_n"]) / max(1, int(r["edited_n"])) for r in rows_]
    po = [int(r["pim_only_hit_edited_n"]) / max(1, int(r["edited_n"])) for r in rows_]
    fig, ax = plt.subplots(figsize=(9.4, 5.6))
    ax.barh(y - w, th, height=w, color=BLUE, label="TruFor hit rate (edited)")
    ax.barh(y, ph, height=w, color=ORANGE, label="PIM hit rate (edited)")
    ax.barh(y + w, po, height=w, color=AQUA, label="PIM-only hit rate (edited)")
    for i, r in enumerate(rows_):
        ax.text(1.01, i, f"ed={r['edited_n']}/n={r['n_labeled']}", va="center", fontsize=7, color=SUB)
    ax.set_yticks(y); ax.set_yticklabels([r["value"] for r in rows_], fontsize=8)
    ax.set_xlim(0, 1.35); ax.set_xlabel("rate among edited images (bbox IoU≥0.1)")
    ax.set_title("Per-dataset expert localization coverage (combined336; only datasets with edited images)", fontsize=10)
    ax.legend(frameon=False, fontsize=7, loc="lower right"); clean(ax)
    fig.tight_layout(); fig.savefig(FIG / "fig12_domain_localization.png", dpi=170); plt.close(fig)


def fig_generalization():
    gen = json.load(open(OUT / "threshold_generalization.json"))
    lodo = gen["candidate_level_trufor_hit_model"]["leave_one_dataset_out"]
    items = [(k, v.get("auroc"), v.get("n_test"), v.get("positives")) for k, v in lodo.items() if v.get("auroc") is not None]
    items.sort(key=lambda x: x[1])
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    y = np.arange(len(items))
    ax.barh(y, [x[1] for x in items], color=BLUE, height=0.55)
    for i, (name, auc, n, pos) in enumerate(items):
        ax.text(auc + 0.005, i, f"{auc:.3f} (n={n}, pos={pos})", va="center", fontsize=7, color=SUB)
    ax.set_yticks(y); ax.set_yticklabels([x[0] for x in items], fontsize=8)
    ax.set_xlim(0.5, 1.12); ax.set_xlabel("leave-one-dataset-out AUROC (candidate hit model)")
    ax.set_title("Exploratory leave-one-dataset-out generalization (runtime-visible features; not exported)", fontsize=9.5)
    clean(ax)
    fig.tight_layout(); fig.savefig(FIG / "fig13_generalization_lodo.png", dpi=170); plt.close(fig)


def main():
    manifest = M.build_manifest()
    fig_dataset_composition(manifest)
    figure_matrix = rows("trufor_response_reliability_matrix.csv")
    fig_trufor_matrices(figure_matrix)
    fig_trufor_score_bands()
    fig_threshold_pr()
    fig_pim_bins()
    fig_pim_features_incremental()
    fig_dual_spatial()
    fig_mllm()
    fig_domain()
    fig_generalization()
    print("figures", len(list(FIG.glob("*.png"))), sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
