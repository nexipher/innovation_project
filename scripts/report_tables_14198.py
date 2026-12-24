#!/usr/bin/env python3
"""Print markdown tables from §14.198 analysis summaries for REPORT assembly."""
from __future__ import annotations

import json
from pathlib import Path

BASE = Path("/root/autodl-tmp/innovation_project/sft_data/trufor_full_regression_14198_20261224")
A = BASE / "analysis"


def j(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def row(vals):
    return "| " + " | ".join("" if v is None else str(v) for v in vals) + " |"


def fast_table(sub, title):
    print(f"\n### {title}")
    print("| arm | n | 正确(acc) | 错 | 弃权 | 系统失败 | raw正确 | Real正确/FP/弃权 | Fake检出/漏检Real/弃权 | P/R/F1 | 覆盖/已决acc | calls均值 | 单专家正确 | PIM | retries |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for arm in ("A0", "A1"):
        m = sub["fast"].get(arm)
        if not m:
            continue
        print(row([arm, m["n"], f"{m['overall_correct']} ({m['overall_accuracy']})",
                   m["overall_wrong"], m["overall_abstain"], m["overall_system_failure"],
                   m["raw_overall_correct"],
                   f"{m['real_correct']}/{m['real_fp']}/{m['real_abstain']}",
                   f"{m['fake_detect']}/{m['fake_miss_real']}/{m['fake_abstain']}",
                   f"{m['precision_fake']}/{m['recall_fake']}/{m['f1_fake']}",
                   f"{m['deterministic_coverage']}/{m['decided_accuracy']}",
                   m["calls_mean"], f"{m['single_expert_correct']}/{m['single_expert']}",
                   m["pim_called"], m["format_retries"]]))


def deep_table(sub, title):
    print(f"\n### {title}")
    print("| arm | n | 总体正确(acc) | 错 | 弃权 | 系统失败 | Real正确/FP/弃权 | Fake检出/漏检Real/弃权 | 局部正确(acc) | TP/FP/FN/TN | 局部分类/精确/召回/F1 | 编辑检出率 | loc_hit | bbox/mask IoU | turns/calls | synth完成 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for arm in ("B0", "B1"):
        m = sub["deep"].get(arm)
        if not m:
            continue
        v = m["valid"]
        cm = m["confusion_valid"]["overall"]
        fake_detect = cm.get("Fake->Fake", 0)
        fake_miss_real = cm.get("Fake->Real", 0)
        fake_abstain = cm.get("Fake->Uncertain", 0)
        print(row([arm, v["n"], f"{v['overall_correct']} ({v['overall_accuracy']})",
                   v["overall_error"], v["overall_abstain"], v["overall_system_failure"],
                   f"{v['real_correct']}/{v['real_fp']}/{v['real_abstain']}",
                   f"{fake_detect}/{fake_miss_real}/{fake_abstain}",
                   f"{v['local_correct']} ({v['local_accuracy']})",
                   f"{v['local_tp']}/{v['local_fp']}/{v['local_fn']}/{v['local_tn']}",
                   f"{v['local_accuracy']}/{v['local_precision']}/{v['local_recall']}/{v['local_f1']}",
                   v["edited_detection_rate"], f"{v['loc_hit_n']}/{v['edited_n']}",
                   f"{v['loc_bbox_iou_mean']}/{v['loc_mask_iou_mean']}",
                   f"{m['cost']['model_turns_mean']}/{m['cost']['expert_calls_mean']}",
                   f"{m['report_quality']['synthesis_completed_n']}/{v['n']}"]))


def paired_table(ps, title):
    print(f"\n### {title}")
    print("| pair | n | old_correct | new_correct | Δacc | McNemar p | Δacc 95%CI | ΔF1 95%CI | ΔrealFP 95%CI |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, p in ps.items():
        if not p:
            continue
        d = p["delta_new_minus_old"]
        ci = p["bootstrap"]["ci95"]
        key = "f1_fake"
        print(row([name, p["n"], p["n_overall_correct_old"], p["n_overall_correct_new"],
                   d.get("overall_accuracy"), p["mcnemar"]["mcnemar_exact_p"],
                   f"{ci['overall_accuracy'][0]}..{ci['overall_accuracy'][1]}",
                   f"{ci.get(key,[None,None])[0]}..{ci.get(key,[None,None])[1]}",
                   f"{ci['real_fp_rate'][0]}..{ci['real_fp_rate'][1]}"]))


def layer_table(sub, arm, title):
    print(f"\n### {title} ({arm})")
    print("| layer | n | labeled | edited | 候选/GT强采纳 | 强拒 | 错采纳 | 高响应低可靠采纳(正确) | 非强GT采纳 | 正确排除 | 弃权 | PIM | 样本数(图) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    layers = sub["deep"][arm]["layers_primary"]
    for i in range(1, 10):
        x = layers[str(i)]
        if not x.get("image_n"):
            print(row([i, 0, 0, 0, "", "", "", "", "", "", "", "", "", 0]))
            continue
        print(row([i, x["image_n"], x["labeled_n"], x["edited_n"],
                   f"{x['candidate_delivered_n']}/{x['strong_on_gt_adopted_n']}",
                   x["strong_on_gt_rejected_n"], x["wrong_adoption_n"],
                   f"{x['high_response_lower_rel_adopted_n']}({x['high_response_lower_rel_correct_adopted_n']})",
                   x["nonstrong_on_gt_adopted_n"], x["correct_exclusion_n"],
                   x["abstain_local_n"], x["pim_followup_n"],
                   x["image_correct_strong_adoption_n"]]))


def main():
    s = j(A / "summary.json")
    s60 = j(A / "summary_60.json")
    s80 = j(A / "summary_80.json")
    for name in ("orig16", "orig_remaining44", "orig60"):
        fast_table(s60["subsets"][name], f"fast {name}")
        deep_table(s60["subsets"][name], f"deep {name}")
    for name in ("cross12", "cross_remaining68_valid64", "cross80_valid76", "cross80_all80"):
        fast_table(s80["subsets"][name], f"fast {name}")
        deep_table(s80["subsets"][name], f"deep {name}")
    fast_table(s["subsets"]["merged_valid136"], "fast merged_valid136")
    deep_table(s["subsets"]["merged_valid136"], "deep merged_valid136")
    paired_table(s60["paired_statistics"]["orig60"], "paired orig60")
    paired_table(s60["paired_statistics"]["orig_remaining44"], "paired orig_remaining44")
    paired_table(s80["paired_statistics"]["cross12"], "paired cross12")
    paired_table(s80["paired_statistics"]["cross_remaining68_valid64"], "paired cross_remaining68_valid64")
    paired_table(s["paired_statistics"]["merged_valid136"], "paired merged_valid136")
    layer_table(s["subsets"]["merged_valid136"], "B0", "layers merged136")
    layer_table(s["subsets"]["merged_valid136"], "B1", "layers merged136")
    print("\n### PIM summaries")
    print(json.dumps(s["pim"], ensure_ascii=False, indent=1)[:8000])


if __name__ == "__main__":
    main()
