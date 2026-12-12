#!/usr/bin/env python3
"""Render the C vs §14.119 R table from report.json."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    data = json.load(open(HERE / "report.json"))
    c, r = data["metrics"]["C"], data["metrics"]["D"]
    rows = [
        ("总体判对 /16", "correct"), ("总体弃权", "abstain"),
        ("真图判对 /4", "real_correct"), ("真图误报", "real_fp"),
        ("真图弃权", "real_abstain"), ("Fake 检出 /12", "fake_detected"),
        ("局部 Tampered /8", "local_tampered"),
        ("局部 Not tampered /8", "local_not_tampered"),
        ("局部弃权 /8", "local_abstain"), ("局部误报 /8", "local_fp"),
        ("IoU（8 编辑图）", "iou"), ("专家调用", "calls"),
        ("模型轮次", "turns"), ("closure_review", "closure_reviews"),
        ("closure 补测", "closure_retest"), ("closure 解释", "closure_explain"),
        ("局部覆盖 /16", "local_coverage"),
        ("局部覆盖（编辑图）", "local_coverage_edited"),
        ("局部覆盖（未编辑图）", "local_coverage_unedited"),
        ("PROBE 调用", "tool_calls.probe"), ("TruFor 调用", "tool_calls.trufor"),
        ("PIM 调用", "tool_calls.pim"),
        ("PIM 首调", "first_calls.pim"),
        ("双局部专家样本", "both_local"),
        ("PIM 在 TruFor 后", "pim_after_trufor"),
        ("生成 token 总量", "generated_tokens"),
        ("截断调用", "truncated_calls"),
        ("格式重试", "format_retries"),
        ("协议违规", "protocol_violations"),
        ("峰值显存 GB", "peak_vram_gb"),
        ("耗时 s", "elapsed"),
    ]

    def get(d, key):
        for part in key.split("."):
            d = d.get(part) if isinstance(d, dict) else None
        return d

    changes = data.get("changes") or []
    unedited = [x for x in changes if x["truth"].endswith("/Not tampered")]
    extra = []
    for label, value in (("未编辑图局部 Not /8", "Not tampered"),
                         ("未编辑图局部 Uncertain /8", "Uncertain"),
                         ("未编辑图局部 Tampered /8", "Tampered")):
        cv = sum((x.get("C") or "").endswith("/" + value) for x in unedited)
        rv = sum((x.get("D") or "").endswith("/" + value) for x in unedited)
        extra.append((label, cv, rv))

    lines = ["# §14.119 C vs R（正式 v2）", "",
             "| 指标 | C §14.115 | R §14.119 | 变化 |", "|---|---:|---:|---:|"]
    for label, key in rows:
        cv, rv = get(c, key), get(r, key)
        delta = ""
        if isinstance(cv, (int, float)) and isinstance(rv, (int, float)):
            delta = f"{rv - cv:+g}"
        lines.append(f"| {label} | {cv if cv is not None else '—'} | "
                     f"{rv if rv is not None else '—'} | {delta} |")
    for label, cv, rv in extra:
        lines.append(f"| {label} | {cv} | {rv} | {rv - cv:+g} |")
    (HERE / "c_vs_r.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
