"""Apply the seven closing-turn label rewrites to the 24-trace SFT trial set.

Only the final assistant turn (`<reasoning>` + `<verdict>`) changes.  Every
earlier turn, the tool-result payloads and `evidence_chain` are copied
unchanged and hash-checked before/after.  The original candidate traces are
never modified; the rewritten set lives under `sft_data/sft_trial_20261130/rewritten/`.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
TRIAL = ROOT / "sft_data/sft_trial_20261130"
CANDIDATE = ROOT / "sft_data/sft_candidates_20261127"
PROPOSAL = TRIAL / "relabel_proposal.json"
SELECTION = ROOT / "sft_data/lora_small_20261128/selection_pending.json"
TRAINING_LIST = TRIAL / "training_list.csv"
OUT = TRIAL / "rewritten"

REASONING = {
    "genimage__SD15__459_sdv5_00195__q95": (
        "TruFor 0.9799 在内衣蕾丝边缘和肩带形成高响应，可靠性图在该区域较高，"
        "说明存在值得核查的局部差异；但异常图只能提示差异位置，缺少可核对的"
        "内容替换边界或独立编辑痕迹，不能据此判 Tampered。整图分项由 PROBE "
        "0.9999 支持 AI-generated；当前规则下整图 AI-generated 不替代局部测量，"
        "局部证据不足，记 Uncertain；总体由整图来源判 Fake，certainty Medium。"
    ),
    "single_probe__genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95": (
        "PROBE 0.9672 高于阈值，支持整图 AI-generated；本会话只调用了 PROBE，"
        "TruFor 未测量，局部问题没有可用证据。当前规则不允许在局部未测量时下"
        "结论，也不把整图生成直接当作局部结论，因此局部保留 Uncertain。"
        "总体由整图来源判 Fake，certainty Medium。"
    ),
    "genimage__ADM__921_adm_7__q95": (
        "PROBE 0.9898 高于阈值，支持整图 AI-generated；TruFor 0.1590 低于阈值，"
        "异常图没有大面积高响应，可靠性图整体较高，文字和纸张区域没有可靠的"
        "局部响应。当前规则下整图 AI-generated 不替代局部测量；局部按 TruFor "
        "的低响应记 Not tampered。总体 Fake，certainty High。"
    ),
    "genimage__BigGAN__545_biggan_00074__q95": (
        "PROBE 0.9959 高于阈值，支持整图 AI-generated；TruFor 0.2474 低于阈值，"
        "异常图没有大面积高响应，器物表面纹样的响应很弱，可靠性图整体较高。"
        "整图生成不替代局部测量；局部按 TruFor 记 Not tampered。总体 Fake，"
        "certainty High。"
    ),
    "genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95": (
        "PROBE 0.9672 高于阈值，支持整图 AI-generated；TruFor 0.1489 低于阈值，"
        "口鼻区域只有宽而低的中等响应，且可靠性图在该区域偏低，不能作为独立"
        "篡改证据。整图生成不替代局部测量；局部记 Not tampered。总体 Fake，"
        "certainty High。"
    ),
    "genimage__Midjourney__229_midjourney_197__q95": (
        "PROBE 0.9886 高于阈值，支持整图 AI-generated；TruFor 0.5149 仅略高于"
        "阈值，异常图在狗身大部有高响应，但可靠性图在该区域明显偏低，且没有"
        "可核对的内容替换边界，不能据此判 Tampered。整图生成不替代局部测量；"
        "局部证据不足，记 Uncertain。总体由整图来源判 Fake，certainty Medium。"
    ),
    "genimage__Wukong__217_wukong_image88__q95": (
        "PROBE 0.9999 接近 1，支持整图 AI-generated；TruFor 0.8075，异常图在"
        "狗头部和耳朵有高响应，可靠性中等偏高，但没有独立的局部内容替换边界，"
        "头部响应与整图生成内容难以区分，不能据此判 Tampered。整图生成不替代"
        "局部测量；局部记 Uncertain。总体 Fake，certainty Medium。"
    ),
}


def _sha(payload) -> str:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _final_verdict(text: str) -> tuple[re.Match, dict]:
    match = re.search(r"<verdict>\s*(\{.*\})\s*</verdict>", text, re.S)
    if not match:
        raise SystemExit("final assistant turn has no <verdict> block")
    return match, json.loads(match.group(1))


def main() -> int:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))["sample_ids"]
    if len(selection) != 24:
        raise SystemExit(f"expected 24 selected samples, got {len(selection)}")
    records = {row["sample_id"]: row
               for row in json.loads((CANDIDATE / "records.json").read_text(
                   encoding="utf-8"))}
    proposals = {row["sample_id"]: row
                 for row in json.loads(PROPOSAL.read_text(encoding="utf-8"))["samples"]}
    if set(proposals) - set(selection):
        raise SystemExit("proposal sample not in the 24-sample selection")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "traces").mkdir(exist_ok=True)

    rewritten = []
    report = {
        "schema": "sft_trial_rewrite/1",
        "selection": str(SELECTION.relative_to(ROOT)),
        "proposal": str(PROPOSAL.relative_to(ROOT)),
        "samples": len(selection),
        "rewritten": len(proposals),
        "invariants": {
            "earlier_turns_unchanged": True,
            "evidence_chain_unchanged": True,
            "images_and_tool_payloads_unchanged": True,
        },
        "cases": [],
    }
    out_records = []
    for sid in selection:
        record = copy.deepcopy(records[sid])
        source_trace = ROOT / record["trace_path"]
        trace = json.loads(source_trace.read_text(encoding="utf-8"))
        conversations = trace["conversations"]
        if conversations[-1].get("from") != "gpt":
            raise SystemExit(f"{sid}: last turn is not assistant")
        earlier_sha = _sha(conversations[:-1])
        evidence_sha = _sha(trace.get("evidence_chain"))
        old_turn = conversations[-1]["value"]
        case = {
            "sample_id": sid,
            "source_trace": str(source_trace.relative_to(ROOT)),
            "trace": str((OUT / "traces" / source_trace.name).relative_to(ROOT)),
            "rewritten": sid in proposals,
        }
        if sid in proposals:
            _, old_verdict = _final_verdict(old_turn)
            if old_verdict.get("local_manipulation") != "Not applicable":
                raise SystemExit(
                    f"{sid}: expected old local Not applicable, got "
                    f"{old_verdict.get('local_manipulation')!r}")
            proposed = proposals[sid]
            if proposed["old_local"] != "Not applicable":
                raise SystemExit(f"{sid}: proposal old_local is not Not applicable")
            new_verdict = {
                "verdict": proposed["proposed_verdict"]["verdict"],
                "whole_image_generation": proposed["proposed_verdict"][
                    "whole_image_generation"],
                "local_manipulation": proposed["proposed_verdict"][
                    "local_manipulation"],
                "suspicious_regions": old_verdict.get("suspicious_regions") or [],
                "certainty": proposed["proposed_verdict"]["certainty"],
                "primary_evidence": proposed["proposed_verdict"][
                    "primary_evidence"],
                "report": proposed["proposed_verdict"]["report"],
            }
            new_turn = (
                "<reasoning>\n"
                + REASONING[sid]
                + "\n</reasoning>\n<verdict>\n"
                + json.dumps(new_verdict, ensure_ascii=False)
                + "\n</verdict>"
            )
            conversations[-1]["value"] = new_turn
            trace_verdict = trace["final_verdict"]
            for key in ("verdict", "whole_image_generation", "local_manipulation",
                        "certainty", "primary_evidence", "report",
                        "suspicious_regions"):
                trace_verdict[key] = new_verdict[key]
            record.update({
                "local_manipulation": new_verdict["local_manipulation"],
                "certainty": new_verdict["certainty"],
                "primary_evidence": new_verdict["primary_evidence"],
                "report": new_verdict["report"],
                "target_verdict": new_verdict,
                "target_matches_record": True,
                "relabel_source": str(PROPOSAL.relative_to(ROOT)),
                "relabel_scope": "closing reasoning/verdict turn only",
            })
            case.update({
                "old_local": old_verdict.get("local_manipulation"),
                "new_local": new_verdict["local_manipulation"],
                "certainty": new_verdict["certainty"],
                "reasoning_chars": len(REASONING[sid]),
            })
        # Invariants: only the closing assistant turn may change.
        if _sha(conversations[:-1]) != earlier_sha:
            raise SystemExit(f"{sid}: earlier turns changed")
        if _sha(trace.get("evidence_chain")) != evidence_sha:
            raise SystemExit(f"{sid}: evidence chain changed")
        destination = OUT / "traces" / source_trace.name
        destination.write_text(
            json.dumps(trace, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        record["trace_path"] = str(destination.relative_to(ROOT))
        out_records.append(record)
        report["cases"].append(case)

    (OUT / "records.json").write_text(
        json.dumps(out_records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "rewrite_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Keep a training list whose trace_path points at the rewritten traces.
    with TRAINING_LIST.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_id = {row["sample_id"]: row for row in out_records}
    fields = list(rows[0]) + ["rewrite_applied"]
    with (OUT / "training_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            record = by_id[row["sample_id"]]
            row = dict(row)
            row["trace_path"] = record["trace_path"]
            row["rewrite_applied"] = row["sample_id"] in proposals
            writer.writerow(row)

    lines = [
        "# 24 条 SFT 小试：closing turn 改写",
        "",
        f"- 改写 {len(proposals)} 条生成图的旧 `Not applicable` 局部标签；"
        "其余 17 条原样保留。",
        "- 每条只替换最后一个 assistant turn（`<reasoning>` + `<verdict>`）；"
        "此前的规划/调用 turn、工具返回、附件图片和 `evidence_chain` 逐项哈希校验未变。",
        "- 原始 `sft_data/sft_candidates_20261127/` 未被修改。",
        "",
        "| sample | 旧局部 | 新局部 | certainty |",
        "|---|---|---|---|",
    ]
    for case in report["cases"]:
        if case["rewritten"]:
            lines.append(f"| `{case['sample_id']}` | {case['old_local']} | "
                         f"{case['new_local']} | {case['certainty']} |")
    lines += [
        "",
        "产物：`records.json`、`traces/`、`training_list.csv`、`rewrite_report.json`。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "samples": len(out_records),
                      "rewritten": len(proposals),
                      "invariants": report["invariants"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
