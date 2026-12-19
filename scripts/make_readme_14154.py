#!/usr/bin/env python3
"""Render README.md for the §14.154 three-image validation result."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14154_20261219"
TARGET_IDS = [
    "columbia__canong3_kodakdcs330_sub_13__edited",
    "columbia__canong3_kodakdcs330_sub_18__edited",
    "eb_gen_016_letter_style_real__edited",
]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    comp = load(EXP / "analysis" / "comparison.json")
    summary = load(EXP / "run_summary.json")
    meta = load(EXP / "runs" / "three" / "run_meta.json")
    validation = summary.get("validation") or {}
    env = summary.get("env_before") or {}
    lines = [
        "# §14.154 最终标签一致性检查与预算分配修复——三图验证",
        "",
        "## 范围与配置",
        "",
        "- 分支 `codex/deep-investigation-state`；基于 §14.152 runtime 与 "
        "§14.153 离线分析，仅改控制器最终标签一致性优先级/反馈合并/"
        "一次 extra final-only 纠正及 `fp8_per_image.csv` 导出，保留 "
        "§14.151 首调策略、局部证据融合、调查结束条件、PIM 自主复核、"
        "区域引用与快判不变；未改专家/缓存/阈值，未 SFT/200图/合 main。",
        "- 配置与 §14.152 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，"
        "BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家与 "
        "baseline60 缓存，分离阶段、双目标、LAST CHECK、candidate "
        "exclusion、独立 synthesis，turn budget 9，expert limit 5，"
        "max_new_tokens 2048。",
        f"- 运行：`{summary.get('started_at')}` → "
        f"`{summary.get('finished_at')}`，exit={summary.get('exit_code')}，"
        f"records={validation.get('n_records')}，failures="
        f"{validation.get('n_failures')}；validation.ok="
        f"{validation.get('ok')}；GPU `{env.get('gpu')}`；cgroup limit "
        f"{env.get('cgroup_memory_limit')}。",
        f"- Prompt hash 校验：prompt_mismatch={validation.get('prompt_mismatch')}"
        f"；artifact_mismatch={validation.get('artifact_mismatch')}（与 "
        "§14.152 相同基础/调查/正式/阶段切换/LAST CHECK/schema/用户请求 "
        "哈希）。",
        "- 复现：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 "
        "python scripts/run_three_14154.py`；"
        "对照：`python scripts/compare_three_14154.py`；"
        "本章 `README.md`：`python scripts/make_readme_14154.py`。",
        "",
        "## 逐图对照（旧 §14.152 C → 新 §14.154）",
        "",
        "| sample_id | 旧 verdict/local | 新 verdict/local | 旧/新 turns | "
        "旧/新 experts | 旧/新 validation | 旧/新 synthesis | 整链/共享证据一致 |",
        "|---|---|---|---:|---:|---|---|---|",
    ]
    for sid in TARGET_IDS:
        c = comp["images"][sid]
        o, n = c["old"], c["new"]
        ov = o.get("verdict_validation") or {}
        nv = n.get("verdict_validation") or {}
        lines.append(
            f"| `{sid}` | {o['verdict']}/{o['local_manipulation']} | "
            f"{n['verdict']}/{n['local_manipulation']} | "
            f"{o['model_turns']} / {n['model_turns']} | "
            f"{o['expert_calls']} / {n['expert_calls']} | "
            f"{ov.get('status')} / {nv.get('status')} | "
            f"{o['synthesis_status']} / {n['synthesis_status']} | "
            f"{c['evidence_comparison']['same_order_and_metrics']} / "
            f"{c['evidence_comparison']['shared_evidence_same_metrics']} |")
    lines += [
        "",
        "## 新轮次核算与纠错细节",
        "",
        "| sample_id | normal turns | extra final-only turns | total turns | "
        "extra trigger | extra status / failure_reason | validation failed |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for sid in TARGET_IDS:
        c = comp["images"][sid]
        n = c["new"]
        nv = n.get("verdict_validation") or {}
        ta = n.get("turn_accounting") or {}
        extra = nv.get("extra_final_only") or {}
        lines.append(
            f"| `{sid}` | {ta.get('normal_model_turns')} | "
            f"{ta.get('extra_final_validation_turns')} | "
            f"{ta.get('total_model_turns')} | "
            f"{extra.get('trigger_reason')} | "
            f"{extra.get('status')} / {extra.get('failure_reason')} | "
            f"{n.get('verdict_validation_failed')} |")
    def _pair(sid, field):
        c = comp["images"][sid]
        return c["old"].get(field), c["new"].get(field)

    c13 = comp["images"][TARGET_IDS[0]]
    c18 = comp["images"][TARGET_IDS[1]]
    c16 = comp["images"][TARGET_IDS[2]]
    bbox13 = (c13["new"]["suspicious_regions"] or [{}])[0].get("bbox")
    bbox18 = (c18["new"]["suspicious_regions"] or [{}])[0].get("bbox")
    bbox16 = (c16["new"]["suspicious_regions"] or [{}])[0].get("bbox")
    lines += [
        "",
        "## 三个关键核对",
        "",
        f"1. `sub13 edited`：旧 `{c13['old']['verdict']}/"
        f"{c13['old']['local_manipulation']}`（turns={c13['old']['model_turns']}，"
        f"validation={(c13['old'].get('verdict_validation') or {}).get('status')}，"
        f"synthesis={c13['old']['synthesis_status']}）→ 新 "
        f"`{c13['new']['verdict']}/{c13['new']['local_manipulation']}`"
        f"（turns={c13['new']['model_turns']}，validation="
        f"{(c13['new'].get('verdict_validation') or {}).get('status')}，"
        f"synthesis={c13['new']['synthesis_status']}）；共享 TruFor/PIM 证据"
        f"顺序/指标一致={c13['evidence_comparison']['shared_evidence_same_metrics']}，"
        f"保留原局部 bbox `{bbox13}` 与两 evidence_id；旧版 LAST CHECK 返回补 "
        "probe 的 3→2 专家调用/9→5 轮次返工消失，且未降级局部标签。",
        f"2. `sub18 edited`：旧 `{c18['old']['verdict']}/"
        f"{c18['old']['local_manipulation']}` → 新 "
        f"`{c18['new']['verdict']}/{c18['new']['local_manipulation']}`，"
        f"turns={c18['old']['model_turns']}→{c18['new']['model_turns']}，"
        f"experts={c18['old']['expert_calls']}→{c18['new']['expert_calls']}，"
        f"bbox `{bbox18}` 与 TruFor/PIM 证据保持不变；"
        f"validation `{(c18['old'].get('verdict_validation') or {}).get('status')}`"
        f"→`{(c18['new'].get('verdict_validation') or {}).get('status')}`"
        f"（标签冲突由一致性检查在同一次重写中修正，synthesis "
        f"{c18['new']['synthesis_status']}）。",
        f"3. `eb016 edited`：旧 `{c16['old']['verdict']}/"
        f"{c16['old']['local_manipulation']}` → 新 "
        f"`{c16['new']['verdict']}/{c16['new']['local_manipulation']}`，"
        f"turns={c16['old']['model_turns']}→{c16['new']['model_turns']}"
        f"（-2），experts={c16['old']['expert_calls']}→"
        f"{c16['new']['expert_calls']}，bbox `{bbox16}` 与证据保持一致；"
        "原先局部候选复核+结论字段检查+最终一致性三次反馈合并为一次"
        "一致性反馈重写，synthesis 仍 completed。",
        "",
        "## 文件入口",
        "",
        "- `samples_3.json`：复用 §14.152 `combined_60/samples_60.json` "
        "的三条原始样本对象（顺序 sub13, sub18, eb016）。",
        "- `runs/three/`：`records.json/jsonl`、`traces/`、`prompts/`、"
        "`prompt_comparison.json`、`run_meta.json`、`run.log`、`failures.json`。",
        "- `analysis/`：`report.md`（逐图旧/新对话、反馈全文、证据与标签对照）、"
        "`comparison.json`、`turn_comparison.csv`。",
        "- `run_summary.json`：运行时间/命令/环境/校验汇总。",
        "",
        "## 状态",
        "",
        "- 三图验证完成后停止，等待用户确认下一步；未开展完整60/200图/SFT、"
        "未合并 main。",
    ]
    (EXP / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {EXP / 'README.md'}")


if __name__ == "__main__":
    main()
