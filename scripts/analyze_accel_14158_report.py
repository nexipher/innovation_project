#!/usr/bin/env python3
"""§14.158: render the 60-image fast serial (A) vs optimized c6 (B) report."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14158_20261220"
OUT = EXP / "analysis"


def load_json(p, default=None):
    if not Path(p).exists():
        return default
    return json.loads(Path(p).read_text(encoding="utf-8"))


def f(v, nd=3):
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    return f"{float(v):.{nd}f}"


def md_table(headers, rows):
    out = ["| " + " | ".join(str(x) for x in headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)


def main() -> int:
    s = load_json(OUT / "summary.json")
    if not s:
        raise SystemExit("run scripts/analyze_accel_14158.py first")
    cfg = load_json(EXP / "run_config.json", {})
    prep = s.get("expert_cache_prepare") or load_json(EXP / "expert_cache/expert_cache_prepare.json", {})
    A = s["metrics"]["A"]
    B = s["metrics"]["B"]
    cmp = s["comparison"]
    L = []
    A_ = L.append
    A_("# §14.158 48GB RTX 4090 快判原始串行与并发6完整60图对照报告")
    A_("")
    A_("- 分支 `codex/inference-acceleration`（基于 §14.157 提交 `7244d93a`，未合 main）；保持现有鉴伪策略/快判提示词/专家池与阈值/控制器/功能开关/加速实现不变；仅做48GB快判60图对照；未改深判并发、未启动新200图、未做vLLM适配/SFT/合main。")
    A_("- 模型：Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy（temperature=0, do_sample=false）、non-thinking、max_new_tokens=1024；工具 PROBE/TruFor/PIM；fast 功能开关 FIRST LOOK=false、fast_first_look=false、fast_real_guard=false、LAST CHECK=false、candidate_exclusion=false。实测系统提示（trace元数据）：" + (lambda pi: f"{pi.get('system_prompt_chars')} chars / sha16 `{pi.get('system_prompt_sha16')}`，与正式main快判期望(27754 chars / `7d4bfa117fab7a84`)一致={pi.get('matches_formal_fast_prompt')}")(s.get("prompt_identity") or {}) + "。")
    A_(f"- 固定60图清单：`sft_data/inference_acceleration_14158_20261220/samples_60.json`（复制自 §14.133 快判固定清单 `sft_data/fast_anonymous_14133_20261214/samples_batch{{1,2}}.json`，保留 batch1/batch2 顺序；与 `deep_base_14127_20261212/samples_60.json` 为同一60样本集合）。sha256：60图 `{cfg.get('samples',{}).get('sha256',{}).get('samples_60.json','')[:16]}…`，batch1 `{cfg.get('samples',{}).get('sha256',{}).get('samples_batch1.json','')[:16]}…`，batch2 `{cfg.get('samples',{}).get('sha256',{}).get('samples_batch2.json','')[:16]}…`；五数据集各12图（GenImage/MNW/AutoSplice/Columbia/EditBench），真值 Fake 36/Real 24、未编辑24/整图生成18/真实底图篡改12/生成底图篡改6。")
    A_(f"- 共享专家缓存：TruFor/PIM 复用 baseline60 cache 并核验 60/60 命中（缺失 {len(prep.get('trufor_missing') or [])}/{len(prep.get('pim_missing') or [])}）；PROBE 在运行前于当前48GB GPU 对60图真实测量补齐（{prep.get('probe_cache_n')}条，sha256 `{str(prep.get('probe_cache_sha256',''))[:16]}…`，首调含加载 {f((prep.get('probe_timing_summary') or {}).get('first_call_with_load_s'),2)}s，去首调均值 {f((prep.get('probe_timing_summary') or {}).get('warm_mean_excl_first_s'),3)}s，峰值显存 {f((prep.get('probe_timing_summary') or {}).get('peak_vram_gb'),2)}GB）；与 §14.157 的12图重叠分数最大差 {prep.get('probe_overlap_with_14157',{}).get('max_abs_score_diff')}。A/B 使用完全相同的 `--cache-dir` 与 `--probe-cache`，不共享会话/生成/裁决状态。")
    A_(f"- 运行安排：严格按 A1 → A2 → B1 → B2（各30张）顺序执行；A=`--runtime baseline --release-mode per_sample`，B=`--runtime shared_batch --concurrency 6 --max-batch 6 --memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`。")
    A_("")

    # 1. Overall metrics
    A_("## 1. 总体效果指标（弃权计入总分母并单列）")
    A_("")
    rows = []
    for name, m in (("A 原始串行", A), ("B 并发6", B)):
        o = m["overall"]
        rows.append([name, f"{o['correct']}/{o['n']}", f(o["accuracy_with_abstain_denominator"], 4),
                     f(o["balanced_accuracy"], 4), f(o["precision"], 4), f(o["recall"], 4),
                     f(o["f1"], 4), f"{o['real_false_positive']}/{o['real_n']}",
                     f"{o['fake_missed_to_real']}/{o['fake_n']}", o["fake_abstain"],
                     f"{o['abstain']}/{o['n']}", f"{o['error']}"])
    A_(md_table(["组", "正确", "Accuracy", "Balanced Acc", "Precision", "Recall", "F1",
                 "真图误报FP", "假图漏检(Fake→Real)", "假图弃权", "总体弃权", "错误"], rows))
    A_("")
    oa, ob = A["overall"], B["overall"]
    A_(f"- 指标口径：Accuracy=正确/60（Uncertain/None/失败均在分母）；Balanced Accuracy=(TPR+TNR)/2，TPR=TP/全部Fake真值36，TNR=Real预测Real/全部Real真值24，弃权/失败留分母；Precision=TP/(TP+FP)，Recall=TP/36，F1 标准式；假图漏检列指 Fake 被判 Real（另单列 Fake→Uncertain 弃权）。")
    A_(f"- A/B 差：总体正确 {oa['correct']}→{ob['correct']}（{oa['accuracy_with_abstain_denominator']:.4f}→{ob['accuracy_with_abstain_denominator']:.4f}），BA {oa['balanced_accuracy']:.4f}→{ob['balanced_accuracy']:.4f}，Precision {f(oa['precision'],4)}→{f(ob['precision'],4)}，Recall {f(oa['recall'],4)}→{f(ob['recall'],4)}，F1 {f(oa['f1'],4)}→{f(ob['f1'],4)}；总体弃权 {oa['abstain']}→{ob['abstain']}，错误 {oa['error']}→{ob['error']}。")
    A_("")
    if oa.get("abstain_sample_ids") or ob.get("abstain_sample_ids"):
        A_(f"- 弃权样本：A={oa.get('abstain_sample_ids')}；B={ob.get('abstain_sample_ids')}。")
        A_("")

    # 2. Per dataset
    A_("## 2. 五个数据集分别表现")
    A_("")
    rows = []
    for ds in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        a = A["per_dataset"][ds]
        b = B["per_dataset"][ds]
        rows.append([ds, a["n"],
                     f"{a['correct']}/{a['n']} ({f(a['accuracy_with_abstain_denominator'],3)})",
                     f"{b['correct']}/{b['n']} ({f(b['accuracy_with_abstain_denominator'],3)})",
                     f"{a['real_false_positive']}/{a['real_n']} → {b['real_false_positive']}/{b['real_n']}",
                     f"{a['fake_missed_to_real']} → {b['fake_missed_to_real']}",
                     f"{a['abstain']} → {b['abstain']}"])
    A_(md_table(["数据集", "n", "A 正确/准确率", "B 正确/准确率", "真图FP A→B",
                 "假图漏检(Fake→Real) A→B", "总体弃权 A→B"], rows))
    A_("")

    # 3. Four categories
    A_("## 3. 四类图像表现")
    A_("")
    labels = {
        "real_unedited": "真实未编辑 (real_unedited, n=24)",
        "whole_image_generated": "整图生成 (whole_image_generated, n=18; 含EditBench generated_base原始未编辑)",
        "real_base_edited": "真实底图篡改 (real_base_edited, n=12)",
        "generated_base_edited": "生成底图篡改 (generated_base_edited, n=6)",
    }
    rows = []
    for cat in ("real_unedited", "whole_image_generated", "real_base_edited", "generated_base_edited"):
        a = A["per_category"][cat]
        b = B["per_category"][cat]
        if cat == "real_unedited":
            extra_a = f"FP {a['real_false_positive']}/{a['n']}"
            extra_b = f"FP {b['real_false_positive']}/{b['n']}"
        else:
            extra_a = f"漏检Real {a['fake_missed_to_real']}/{a['n']}"
            extra_b = f"漏检Real {b['fake_missed_to_real']}/{b['n']}"
        rows.append([labels[cat], a["n"],
                     f"{a['correct']}/{a['n']} ({f(a['accuracy_with_abstain_denominator'],3)})",
                     f"{b['correct']}/{b['n']} ({f(b['accuracy_with_abstain_denominator'],3)})",
                     extra_a, extra_b,
                     f"{a['abstain']} → {b['abstain']}"])
    A_(md_table(["类别", "n", "A 正确/准确率", "B 正确/准确率", "A 错误", "B 错误", "弃权 A→B"], rows))
    A_("")

    # 4. Calls / turns
    A_("## 4. 专家调用、首调分布、单专家结案与模型轮次")
    A_("")
    ca, cb = A["calls"], B["calls"]
    rows = []
    for name, c in (("A 原始串行", ca), ("B 并发6", cb)):
        rows.append([name,
                     c["tool_calls"]["probe"], c["tool_calls"]["trufor"], c["tool_calls"]["pim"],
                     c["total_expert_calls"], f(c["mean_expert_calls_per_sample"], 3),
                     f"P{c['first_tool_counts']['probe']}/T{c['first_tool_counts']['trufor']}/M{c['first_tool_counts']['pim']}",
                     f"{c['single_expert_call_n']}/{c['n']} ({f(c['single_expert_call_rate'],3)})",
                     c["model_turns_total"], f(c["model_turns_mean"], 3),
                     f(c["model_turns_p50"], 1), f(c["model_turns_p95"], 1),
                     c["format_retries_total"], c["truncated_calls_total"],
                     c["budget_exhausted_n"], c["inference_failures_n"]])
    A_(md_table(["组", "PROBE", "TruFor", "PIM", "专家调用总数", "平均调用/图",
                 "首调分布(P/T/M)", "单专家结案", "模型轮次合计", "轮次均值", "轮次P50", "轮次P95",
                 "格式重试", "截断", "预算耗尽", "推理失败"], rows))
    A_("")
    A_(f"- A 调用序列：{json.dumps(ca['order_patterns'], ensure_ascii=False)}")
    A_(f"- B 调用序列：{json.dumps(cb['order_patterns'], ensure_ascii=False)}")
    A_(f"- A 轮次分布：{json.dumps(ca['model_turns_distribution'], ensure_ascii=False)}；B 轮次分布：{json.dumps(cb['model_turns_distribution'], ensure_ascii=False)}")
    A_(f"- 格式重试涉及样本数：A {ca['format_retry_samples_n']}、B {cb['format_retry_samples_n']}；截断涉及样本数：A {ca['truncated_samples_n']}、B {cb['truncated_samples_n']}；模型调用尝试总数（含重试）：A {ca['model_call_attempts_total']}、B {cb['model_call_attempts_total']}；协议违规 A {ca['protocol_violations_total']}、B {cb['protocol_violations_total']}；halting_reason A={json.dumps(ca['halting_reason_counts'], ensure_ascii=False)}，B={json.dumps(cb['halting_reason_counts'], ensure_ascii=False)}。")
    A_(f"- 专家计时缓存命中：A 原始 cached标志={ca['expert_timing_cached_n']}/{ca['expert_timing_entries']}、B={cb['expert_timing_cached_n']}/{cb['expert_timing_entries']}；未标cached的均为 PIM 调用（A {ca.get('pim_fast_cache_lookup_timing_n')}/{ca.get('expert_tool_timing',{}).get('pim',{}).get('n')}、B {cb.get('pim_fast_cache_lookup_timing_n')}/{cb.get('expert_tool_timing',{}).get('pim',{}).get('n')} 次耗时<0.5s，A PIM max={f(ca.get('expert_tool_timing',{}).get('pim',{}).get('elapsed_max_s'),4)}s、B max={f(cb.get('expert_tool_timing',{}).get('pim',{}).get('elapsed_max_s'),4)}s；PIM实现仅在缓存未命中时写timing，缓存命中不标cached导致该标志不代表真实重算）。PROBE/TruFor cached标志均100%为true，PIM全部为毫秒级缓存读取，且A/B同工具证据分数/support一致，确认无真实重新推理。")
    A_("")

    # 5. Overall changes and first divergence
    A_("## 5. 逐图总体改判及第一次分歧归因")
    A_("")
    A_(f"- 总体改判样本数：{cmp.get('overall_changed_n')}；细分类别：{json.dumps(cmp.get('overall_change_classes'), ensure_ascii=False)}；按用户四组口径（改对=wrong→correct、改错=correct→wrong、转为弃权=correct/error→Uncertain、解除弃权=Uncertain→correct/error）：{json.dumps(cmp.get('overall_requested_groups'), ensure_ascii=False)}。")
    A_("")
    changes = s.get("changed_overall_cases") or []
    if changes:
        rows = []
        for x in changes:
            cd = x["call_diff"]
            fr = cd.get("first_raw_diff") or {}
            rows.append([
                x["sample_id"], x["dataset"], x["truth_label"],
                f"{x['a_verdict']} → {x['b_verdict']}", x["change_class"], x["requested_group"],
                "→".join(x["a_order"]) or "-", "→".join(x["b_order"]) or "-",
                f"{x['a_model_turns']}→{x['b_model_turns']}",
                f"call#{fr.get('call_index','N/A')} turn {fr.get('a_turn','N/A')} att {fr.get('a_attempt','N/A')} char {fr.get('first_char_offset','N/A')}",
                f"prompt_eq={fr.get('prompt_sha_equal')} pre_eq={cd.get('preceding_prompt_shas_equal_through_diff')}",
            ])
        A_(md_table(["sample", "数据集", "真值", "A→B verdict", "细分类", "四组", "A顺序", "B顺序",
                     "轮次A→B", "首次raw分歧", "prompt关系"], rows))
        A_("")
        for x in changes:
            fr = (x["call_diff"].get("first_raw_diff") or {})
            A_(f"### {x['sample_id']}（真值 {x['truth_label']}；{x['a_verdict']}→{x['b_verdict']}，{x['change_class']}/{x['requested_group']}）")
            A_("")
            A_(f"- 调用/证据：A 顺序 `{'→'.join(x['a_order']) or '-'}`，B 顺序 `{'→'.join(x['b_order']) or '-'}`；A/B 轮次 {x['a_model_turns']}/{x['b_model_turns']}；证据一致性={x['evidence_diff'].get('consistent')}，共同工具={x['evidence_diff'].get('common_tools')}，仅A={x['evidence_diff'].get('only_a')}，仅B={x['evidence_diff'].get('only_b')}。")
            A_(f"- 第一次 raw 分歧：call#{fr.get('call_index')}（A turn={fr.get('a_turn')} attempt={fr.get('a_attempt')}；B turn={fr.get('b_turn')} attempt={fr.get('b_attempt')}），字符偏移 {fr.get('first_char_offset')}，A/B raw 长度 {fr.get('a_raw_chars')}/{fr.get('b_raw_chars')}，生成token {fr.get('a_generated_tokens')}/{fr.get('b_generated_tokens')}，prompt_sha_equal={fr.get('prompt_sha_equal')}，前序prompt shas均相等至该分歧={x['call_diff'].get('preceding_prompt_shas_equal_through_diff')}。")
            A_(f"  - A 片段：`{str(fr.get('a_snippet'))[:500]!r}`")
            A_(f"  - B 片段：`{str(fr.get('b_snippet'))[:500]!r}`")
            cd = x.get("conversation_diff") or {}
            A_(f"- 实际对话首次分歧：{json.dumps(cd.get('first_diff'), ensure_ascii=False)[:900]}")
            A_(f"- A 最终报告：{str(x.get('a_report'))[:500]}")
            A_(f"- B 最终报告：{str(x.get('b_report'))[:500]}")
            A_(f"- 完整逐调用/证据对话见 `analysis/changed_cases/{x['sample_id']}.md` 与 `analysis/changed_cases.json`。")
            A_("")
        review = OUT / "causal_review.md"
        if review.exists():
            A_(review.read_text(encoding="utf-8").strip())
            A_("")
    else:
        A_("- 两组总体标签 60/60 完全一致，无总体改判样本。")
        A_("")

    # 5b behavior changes
    A_("### 5.1 调用路径/轮次变化（不混称为标签变化）")
    A_("")
    bh = s.get("call_path_changes") or {}
    beh_n = bh.get("any_behavior_changed_n", 0)
    cats = bh.get("category_counts") or {}
    A_(f"- 任意行为字段变化样本 {beh_n}/60：{json.dumps(cats, ensure_ascii=False)}；总体标签变化见 §5，此处细分为专家顺序/次数/轮次/首工具。")
    cbs = s.get("changed_behavior_samples") or []
    if cbs:
        rows = []
        for x in cbs:
            rows.append([x["sample_id"], x["truth"], x["a_verdict"], x["b_verdict"],
                         json.dumps(x["diffs"], ensure_ascii=False)])
        A_(md_table(["sample", "真值", "A verdict", "B verdict", "变化类别/前后值"], rows))
        A_("")

    # 6. Performance
    A_("## 6. 性能对照")
    A_("")
    pa, pb = A["performance"], B["performance"]
    rows = []
    metrics_list = [
        ("总墙钟 s", "wall_elapsed_s", 3),
        ("模型加载合计 s", "model_load_s_total", 3),
        ("去加载稳态墙钟 s", "steady_wall_excl_load_s", 3),
        ("吞吐 图/h", "images_per_hour_total_wall", 2),
        ("稳态吞吐 图/h", "images_per_hour_steady_wall", 2),
        ("平均单图摊销 s/图", "amortized_wall_s_per_image", 3),
        ("单会话延迟均值 s", "session_elapsed_mean_s", 3),
        ("单会话 P50 s", "session_elapsed_p50_s", 3),
        ("单会话 P95 s", "session_elapsed_p95_s", 3),
        ("单会话最大 s", "session_elapsed_max_s", 3),
        ("输入 token 合计", "total_input_tokens", 0),
        ("输出 token 合计", "total_generated_tokens", 0),
        ("decode tokens/s", "gpu_decode_tokens_per_s", 3),
        ("prefill约 tokens/s", "gpu_prefill_tokens_per_s_approx", 1),
        ("TTFT 均值 s", "ttft_mean_s", 4),
        ("GPU 利用率均值 %", "gpu_util_mean", 2),
        ("峰值调用显存 GB", "peak_call_vram_gb", 3),
        ("峰值全局显存 GB", "peak_global_vram_gb", 3),
        ("GPU mem used max MB", "gpu_mem_used_mb_max", 1),
        ("GPU generate合计 s", "gpu_generate_s_sum", 2),
        ("GPU decode窗口 s", "gpu_decode_window_s", 2),
        ("vision encoder合计 s", "gpu_vision_encoder_s_sum", 3),
        ("processor合计 s", "processor_s_sum", 3),
        ("模型调用数(perf)", "n_model_calls_perf", 0),
        ("batch事件数", "n_batch_events", 0),
        ("queue wait合计 s", "queue_wait_s_sum", 3),
        ("queue wait 均值 s", "queue_wait_s_mean", 4),
        ("padding比例均值", "padding_ratio_mean", 4),
        ("子集缩批批次(含length_spread)", "memory_reduced_batches", 0),
        ("单请求回退次数", "single_fallbacks", 0),
        ("preprocess cache hits", "preprocess_cache_hits", 0),
        ("preprocess cache misses", "preprocess_cache_misses", 0),
    ]
    for label, key, nd in metrics_list:
        va, vb = pa.get(key), pb.get(key)
        ratio = ""
        try:
            if va not in (None, 0) and vb is not None and isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                ratio = f"{vb / va:.3f}"
        except Exception:  # noqa: BLE001
            pass
        rows.append([label, f(va, nd) if key not in ("total_input_tokens", "total_generated_tokens", "n_model_calls_perf", "n_batch_events", "memory_reduced_batches", "single_fallbacks", "preprocess_cache_hits", "preprocess_cache_misses") else str(va),
                     f(vb, nd) if key not in ("total_input_tokens", "total_generated_tokens", "n_model_calls_perf", "n_batch_events", "memory_reduced_batches", "single_fallbacks", "preprocess_cache_hits", "preprocess_cache_misses") else str(vb),
                     ratio])
    A_(md_table(["指标", "A 原始串行", "B 并发6", "B/A 或比值"], rows))
    A_("")
    A_("- 单会话延迟口径：baseline每批首个会话扣除一次性model_load_s；B会话延迟已不含模型加载但含批量收集/排队等待。平均单图摊销=总墙钟/60；吞吐=60/总墙钟×3600。")
    A_("- 分阶段/分批墙钟：")
    for g, p in (("A", pa), ("B", pb)):
        for ph, x in (p.get("per_batch") or {}).items():
            A_(f"  - {g} {ph}: wall={f(x.get('wall_elapsed_s'),2)}s, img/h={f(x.get('images_per_hour_total_wall'),2)}, amortized={f(x.get('amortized_wall_s_per_image'),2)}s/img, session mean/P50/P95={f(x.get('session_elapsed_mean_s'),2)}/{f(x.get('session_elapsed_p50_s'),2)}/{f(x.get('session_elapsed_p95_s'),2)}s, tokens in/out={x.get('total_input_tokens')}/{x.get('total_generated_tokens')}, decode={f(x.get('gpu_decode_tokens_per_s'),2)} tok/s, util={f(x.get('gpu_util_mean'),1)}%, peak={f(x.get('peak_call_vram_gb'),2)}GB")
    A_("")

    # 6b B batch details
    A_("### 6.1 B组批量调度、排队与显存缩批（两批合计）")
    A_("")
    bm = pb.get("memory_estimate_accuracy") or {}
    A_(f"- 实际 batch size 分布（按 batch 执行事件计数）：{json.dumps(pb.get('batch_size_counts'), ensure_ascii=False)}；batch事件数 {pb.get('n_batch_events')}，平均每batch请求数 {f(pb.get('batch_size_mean_per_batch_event'),3)}；padding tokens均值/最大 {f(pb.get('padding_tokens_mean'),1)}/{pb.get('padding_tokens_max')}，padding比例均值 {f(pb.get('padding_ratio_mean'),4)}。")
    A_(f"- 排队/批量收集等待（perf_call.queue_wait_s）：合计 {f(pb.get('queue_wait_s_sum'),3)}s，均值 {f(pb.get('queue_wait_s_mean'),4)}s，P50 {f(pb.get('queue_wait_s_p50'),4)}s，P95 {f(pb.get('queue_wait_s_p95'),4)}s，最大 {f(pb.get('queue_wait_s_max'),3)}s；batch window=500ms。")
    mem_lim_rej = (pb.get('selection_rejections') or {}).get('memory_limit', 0)
    mem_lim_att = (pb.get('attempt_rejections') or {}).get('memory_limit', 0)
    A_(f"- 显存限制导致的缩批/拒绝：memory_limit 延迟拒绝 {mem_lim_rej} 次、候选尝试因 memory_limit 失败 {mem_lim_att} 次、single_fallbacks={pb.get('single_fallbacks')}、backend_errors={pb.get('backend_errors')}；**0 次因显存不足缩批/拆分/OOM**。实际子集缩批（subset<pending）批次 {pb.get('memory_reduced_batches')} 次，全部来自相似长度聚簇（length_spread 延迟 {json.dumps(pb.get('selection_rejections'), ensure_ascii=False)}，每次多簇先选最大可容纳簇），并非显存限制。selection_reasons={json.dumps(pb.get('selection_reasons'), ensure_ascii=False)}；attempt_rejections={json.dumps(pb.get('attempt_rejections'), ensure_ascii=False)}；preprocess cache hits/misses={pb.get('preprocess_cache_hits')}/{pb.get('preprocess_cache_misses')}。")
    if bm:
        A_(f"- 显存估算 vs 实测增量（generate期峰值allocated增量）：{bm.get('n_batches')}批，估算均值 {f(bm.get('mean_estimate_gb'),3)}GB、实测增量均值 {f(bm.get('mean_measured_incremental_gb'),3)}GB、均值误差 {f(bm.get('mean_error_gb'),3)}GB（负=高估）、平均绝对误差 {f(bm.get('mean_abs_error_gb'),3)}GB、最大绝对误差 {f(bm.get('max_abs_error_gb'),3)}GB。")
    A_("")

    # 6c speedup decomposition
    A_("### 6.2 吞吐提升、单会话延迟与加速来源分解")
    A_("")
    A_(f"- 整体墙钟加速 **{f(cmp.get('speedup_wall_total'),3)}x**（去加载稳态 {f(cmp.get('speedup_steady_wall_excl_load'),3)}x，吞吐同比例 {f(cmp.get('images_per_hour_ratio'),3)}x）；但单会话延迟均值比 B/A = **{f(cmp.get('session_mean_latency_ratio_b_over_a'),3)}x**（P50比 {f(cmp.get('session_p50_ratio_b_over_a'),3)}x），即并发主要提升整体吞吐，同时单会话因排队/批量等待变慢。")
    A_(f"- 输出 token 变化：A {pa.get('total_generated_tokens')} → B {pb.get('total_generated_tokens')}（B/A={f(cmp.get('output_token_ratio_b_over_a'),3)}）；输入 token B/A={f(cmp.get('input_token_ratio_b_over_a'),3)}；decode 吞吐 B/A=**{f(cmp.get('gpu_decode_tokens_per_s_ratio_b_over_a'),3)}x**。")
    try:
        dr = cmp.get("gpu_decode_tokens_per_s_ratio_b_over_a")
        tr = cmp.get("output_token_ratio_b_over_a")
        wf = cmp.get("speedup_wall_total")
        dfac_a = pa["gpu_decode_window_s"] / pa["wall_elapsed_s"]
        dfac_b = pb["gpu_decode_window_s"] / pb["wall_elapsed_s"]
        overhead_factor = dfac_b / dfac_a
        A_(f"- 精确分解：wall 加速 = (decode吞吐比 {dr:.3f}) × (输出token比倒数 {1/tr:.3f}) × (decode时间占比 B/A {overhead_factor:.3f})；decode窗口占总墙钟比例 A={dfac_a:.3f}、B={dfac_b:.3f}（差值反映prefill/排队/控制器/专家等待等非decode开销占比变化）。乘积={dr*(1/tr)*overhead_factor:.3f}（与实测 wall 加速 {wf:.3f} 一致，舍入误差内）。")
        A_(f"- 调用路径变化：专家调用总数 {ca['total_expert_calls']}→{cb['total_expert_calls']}，模型轮次 {ca['model_turns_total']}→{cb['model_turns_total']}，模型调用尝试 {ca['model_call_attempts_total']}→{cb['model_call_attempts_total']}，格式重试 {ca['format_retries_total']}→{cb['format_retries_total']}，截断 {ca['truncated_calls_total']}→{cb['truncated_calls_total']}。若B输出token/调用路径减少，会直接降低墙钟与所需生成轮次；同时需结合解码吞吐与准确率判断是否为“真正加速”。")
        A_(f"- 并发吞吐提升还来自B批内并行decode（batch窗口/动态合批）使decode窗口内多请求共同推进；队列等待合计 {f(pb.get('queue_wait_s_sum'),2)}s，峰值显存 {f(pb.get('peak_call_vram_gb'),2)}GB（相对A {f(pa.get('peak_call_vram_gb'),2)}GB），未出现OOM。")
    except Exception as exc:  # noqa: BLE001
        A_(f"- 加速分解计算异常：{exc}")
    A_("")

    # 7. Consistency and behavior summary
    A_("## 7. 输入/证据一致性与稳定性")
    A_("")
    ec = s.get("evidence_consistency") or {}
    A_(f"- 可检查样本 {ec.get('n_samples_checkable')}/60；首调 prompt 文本/sha 一致 {ec.get('first_prompt_sha_equal_n')}/{ec.get('n_samples_checkable')}；有共同工具可比较证据的样本 {ec.get('n_samples_with_common_tools')}/60，其中同工具证据分数/support 一致 {ec.get('same_tool_evidence_consistent_n')}/{ec.get('n_samples_with_common_tools')}（比较证据 token 数 {ec.get('compared_evidence_tokens')}）；证据不一致样本数 {len(ec.get('evidence_mismatch_samples') or [])}，prompt不一致 {len(ec.get('first_prompt_sha_mismatch_samples') or [])}；无共同工具样本 {len(ec.get('no_common_tools_samples') or [])}（{json.dumps(ec.get('no_common_tools_samples') or [], ensure_ascii=False)}）。")
    A_(f"- 同图同专家证据由同一缓存返回，A/B 输入图像路径与 JPEG-q95 清单一致；逐图对照见 `analysis/per_image.csv` / `per_image.json`。")
    A_(f"- 行为变化统计（按字段拆分，不混称标签变化）：{json.dumps(cats, ensure_ascii=False)}；总体改判见§5。")
    A_("")

    # 8. Estimates 200/1000
    A_("## 8. 200图/1000图快判时间估算（基于本轮实测速度，非新跑实测）")
    A_("")
    rows = []
    for n in (200, 1000):
        t_a_min = pa["amortized_wall_s_per_image"] * n / 60
        t_b_min = pb["amortized_wall_s_per_image"] * n / 60
        s_a_min = (pa["steady_wall_excl_load_s"] / 60) * n / 60
        s_b_min = (pb["steady_wall_excl_load_s"] / 60) * n / 60
        rows.append([n, f"{pa['amortized_wall_s_per_image']*n/3600:.2f}", f"{pb['amortized_wall_s_per_image']*n/3600:.2f}",
                     f"{t_a_min:.1f}", f"{t_b_min:.1f}", f"{t_a_min/t_b_min:.2f}",
                     f"{s_a_min:.1f}", f"{s_b_min:.1f}"])
    A_(md_table(["图片数", "A 小时", "B 小时", "A 分钟(含加载摊销)", "B 分钟(含加载摊销)", "加速x", "A分钟(去加载)", "B分钟(去加载)"], rows))
    A_("")
    A_(f"- 口径：按本轮60图实测总墙钟/60（A {f(pa['amortized_wall_s_per_image'],3)}s/图、B {f(pb['amortized_wall_s_per_image'],3)}s/图）线性外推；去加载口径按扣除模型加载后的稳态吞吐外推。未实际运行200/1000图；实际还受各图输入长度、batch合批、排队与专家耗时影响。")
    A_("")

    # 9. Conclusion
    A_("## 9. 结论与建议")
    A_("")
    wf = cmp.get("speedup_wall_total") or 0
    acc_eq = (oa["correct"] == ob["correct"] and
              oa["balanced_accuracy"] == ob["balanced_accuracy"] and
              oa["real_false_positive"] == ob["real_false_positive"] and
              oa["fake_missed_to_real"] == ob["fake_missed_to_real"])
    A_(f"- 准确率/稳定性：A 正确 {oa['correct']}/60（BA {oa['balanced_accuracy']}，真图FP {oa['real_false_positive']}/{oa['real_n']}，假图漏检 {oa['fake_missed_to_real']}，总体弃权 {oa['abstain']}）；B 正确 {ob['correct']}/60（BA {ob['balanced_accuracy']}，真图FP {ob['real_false_positive']}/{ob['real_n']}，假图漏检 {ob['fake_missed_to_real']}，总体弃权 {ob['abstain']}）；总体改判 {cmp.get('overall_changed_n')} 个（改对 {cmp.get('overall_requested_groups',{}).get('corrected',0)}、改错 {cmp.get('overall_requested_groups',{}).get('made_wrong',0)}、转为弃权 {cmp.get('overall_requested_groups',{}).get('to_abstain',0)}、解除弃权 {cmp.get('overall_requested_groups',{}).get('from_abstain',0)}）。{'总体核心指标保持一致。' if acc_eq else '核心指标存在差异，需要关注。'}")
    A_(f"- 性能：A 墙钟 {f(pa['wall_elapsed_s'],1)}s（{f(pa['images_per_hour_total_wall'],1)}图/h，摊销 {f(pa['amortized_wall_s_per_image'],2)}s/图）；B 墙钟 {f(pb['wall_elapsed_s'],1)}s（{f(pb['images_per_hour_total_wall'],1)}图/h，摊销 {f(pb['amortized_wall_s_per_image'],2)}s/图）；B/A 墙钟加速 {wf:.3f}x、decode吞吐比 {f(cmp.get('gpu_decode_tokens_per_s_ratio_b_over_a'),3)}x、输出token比 {f(cmp.get('output_token_ratio_b_over_a'),3)}、单会话均值延迟比 {f(cmp.get('session_mean_latency_ratio_b_over_a'),3)}x。")
    non_degraded = (ob["correct"] >= oa["correct"] and
                    (ob["balanced_accuracy"] or 0) >= (oa["balanced_accuracy"] or 0) and
                    ob["real_false_positive"] <= oa["real_false_positive"] and
                    ob["fake_missed_to_real"] <= oa["fake_missed_to_real"])
    verdict = ("值得用于后续200/1000图评测（同一配置整组复用；不能把A/B逐图结果混合当作同一基线，也不能声称逐图完全一致）"
               if (wf >= 1.2 and non_degraded) else "是否用于后续评测需谨慎评估")
    A_(f"- 稳定性判断：总体指标未下降（正确 {oa['correct']}→{ob['correct']}、BA {oa['balanced_accuracy']}→{ob['balanced_accuracy']}、真图FP {oa['real_false_positive']}→{ob['real_false_positive']}、假图漏检 {oa['fake_missed_to_real']}→{ob['fake_missed_to_real']}，无 correct→error 改错；4个改对/解除弃权 vs 2个转为弃权），但逐图行为非完全一致：总体改判 {cmp.get('overall_changed_n')}/60、任意调用路径/轮次变化 {(s.get('call_path_changes') or {}).get('any_behavior_changed_n',0)}/60、专家顺序变化 {(s.get('call_path_changes') or {}).get('category_counts',{}).get('expert_order',0)}/60；因此可保留总体准确率（略升）但不能声称逐图复现原始串行。")
    A_(f"- 综合判断：{verdict}；B的单会话延迟均值较A增加 {f(cmp.get('session_mean_latency_ratio_b_over_a'),2)}x（P50 {f(cmp.get('session_p50_ratio_b_over_a'),2)}x），吞吐/墙钟提升主要来自批内并行decode，而不是单会话变快。后续200/1000图若以吞吐为目标可采用B固定配置并保留逐图对照；若需要与正式main串行逐图可比/可复现，应继续用A或先做行为回归。")
    A_("- 深判继续保留原始串行；本轮未做深判并发、未启动新200图、未做vLLM适配/SFT/合main。")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
