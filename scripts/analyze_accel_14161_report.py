#!/usr/bin/env python3
"""§14.161: render the deep 60-image A/B/C report."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = EXP / "analysis"


def load_json(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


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


def short_sid(sid):
    return sid if len(sid) <= 44 else sid[:41] + "..."


def main() -> int:
    s = load_json(OUT / "summary.json")
    if not s:
        raise SystemExit("run scripts/analyze_accel_14161.py first")
    cfg = load_json(EXP / "run_config.json", {}) or {}
    groups = s["groups"]
    order = ["A", "B", "C"]
    L = []
    A = L.append
    A("# §14.161 深判60图三组对照报告（A Transformers串行 / B vLLM并发4 / C vLLM并发6）")
    A("")
    A("- 分支 `codex/deep-inference-acceleration`（基于 §14.160 fdf28b56，未合并 main）；仅测评与分析，未改鉴伪策略/模型权重 `0c351dd0`/BF16/greedy/non-thinking/调查2048/synthesis1024/系统提示/工具协议/专家权重阈值/FIRST LOOK/LAST CHECK/候选区域与证据分档/独立synthesis流程/JPEG-q95；未迁入 §14.145–§14.155，未做真实在线专家60图/新200图/SFT/合main。")
    A(f"- 样本：复用 §14.158 固定60图 `samples_60.json`（5数据集各12张；真实未编辑/整图生成/真实底图编辑/生成底图编辑；SHA `{cfg.get('samples',{}).get('sha256','')[:16]}`）及两批各30张顺序；专家测量缓存与 §14.158 相同（probe_cache SHA `{cfg.get('expert_cache',{}).get('probe_cache_sha256','')[:16]}`，TruFor/PIM共用baseline60 cache 60/60覆盖）；三组独立运行模型推理/工具选择/裁决/synthesis，不复用他组模型回复或会话状态。")
    A(f"- 三组：A 正式原始串行（Transformers runtime baseline concurrency1 release-mode per_sample 不启用Prefix Cache，48GB当前GPU重新跑完整60图）；B vLLM concurrency4 + enable-prefix-caching（gpu util0.78、max_model_len65536、max_num_batched_tokens8192、mm_processor_cache_gb4.0、max_num_seqs4、limit_images16）；C vLLM concurrency6 + enable-prefix-caching（max_num_seqs6，其余同B）。vLLM 0.13.0 隔离venv `/root/autodl-tmp/vllm_env_14160`（正式系统环境未改），BF16、greedy temperature0、`--generation-config vllm`、`--enable-prompt-tokens-details`。")
    A("- 执行顺序：A1→A2→B1→B2→C1→C2；B组vLLM服务在B1/B2连续运行、C组在C1/C2连续运行（各自仅冷启动一次）。逐批记录见 §2.2。")
    A("")

    # 1 configs / execution
    A("## 1. 配置与执行")
    A("")
    rows = []
    for g in order:
        x = groups[g]
        p = x["performance"]
        rows.append([
            x["label"], x["backend"], x["runtime"], x["concurrency"],
            "on" if x.get("prefix_cache_enabled_flag") else "off",
            f(p.get("cold_start_s"), 1), f(p.get("service_wall_s"), 1),
            f(p.get("total_wall_s"), 1), x["records_count"], p["n_failures"],
        ])
    A(md_table(["组", "backend", "runtime", "并发", "Prefix Cache", "冷启动s", "实际服务墙钟s",
                "总墙钟s", "记录数", "失败"], rows))
    A("")
    A("### 1.1 逐批阶段记录")
    A("")
    rows = []
    for ph in ("A1", "A2", "B1", "B2", "C1", "C2"):
        ps = load_json(OUT / f"phase_{ph}_stats.json")
        if not ps:
            continue
        rows.append([
            ph, ps.get("group"), f"{ps.get('n_records')}/{ps.get('n_expected')}",
            ps.get("n_failures"), f(ps.get("wall_elapsed_s"), 1),
            f"{ps.get('overall_correct')}/30", f(ps.get("overall_acc"), 4),
            f"{ps.get('local_correct')}/30", f(ps.get("local_accuracy"), 4),
            f"{ps.get('local_tp')}/{ps.get('local_fp')}/{ps.get('local_abstain')}",
            ps.get("total_expert_calls"), ps.get("model_turns_total"),
            ps.get("truncated_calls_total"), ps.get("format_retries_total"),
            ps.get("budget_exhausted_n"), ps.get("synthesis_completed_n"),
        ])
    if rows:
        A(md_table(["批", "组", "records", "失败", "批次墙钟s", "总体正确", "总体Acc",
                    "局部正确", "局部Acc", "局部TP/FP/弃权", "专家调用", "轮次", "截断",
                    "格式重试", "预算耗尽", "synthesis完成"], rows))
        A("")
    for g in ("B", "C"):
        gm = groups[g].get("group_meta") or {}
        if gm:
            A(f"- `{g}` 组服务：cold_start={f(gm.get('cold_start_s'),2)}s，service_wall={f(gm.get('service_wall_s'),2)}s，total_wall={f(gm.get('total_wall_s'),2)}s，两批间隔={f(gm.get('inter_batch_gap_s'),2)}s，vLLM={gm.get('vllm_version')}，KV={((gm.get('server_log_info') or {}).get('kv_cache_tokens'))} tokens/{((gm.get('server_log_info') or {}).get('kv_cache_memory_gib'))}GiB，max_model_len={gm.get('max_model_len')}，gpu_mem_util={gm.get('gpu_memory_utilization')}。")
    A("")

    # 2 accuracy and localization
    A("## 2. 准确率与定位能力对照")
    A("")
    A("### 2.1 总体与局部（弃权计入总分母并单列）")
    A("")
    rows = []
    for g in order:
        x = groups[g]
        a = x["accuracy"]
        lm = x["local_metrics"]
        rows.append([
            x["label"], f"{a.get('overall_correct')}/60", f(a.get("overall_accuracy_with_abstain_denominator"), 4),
            f(a.get("overall_balanced_accuracy"), 4), f(a.get("overall_precision"), 4),
            f(a.get("overall_recall"), 4), f(a.get("overall_f1"), 4),
            f"{a.get('overall_real_false_positive')}/24", f"{a.get('overall_fake_missed_to_real')}/36",
            a.get("overall_fake_abstain"), a.get("overall_abstain"),
            f"{lm.get('local_correct')}/60", f(lm.get("local_accuracy"), 4),
            f(lm.get("local_precision"), 4), f(lm.get("local_recall"), 4), f(lm.get("local_f1"), 4),
            f"{lm.get('local_detection_tp')}/18 ({f(lm.get('local_detection_rate'),4)})",
            f"{lm.get('local_fp')}/42 ({f(lm.get('local_fp_rate'),4)})",
            f"{lm.get('local_edited_abstain')}/18 ({f(lm.get('local_edited_abstain_rate'),4)})",
            f"{lm.get('local_unedited_abstain')}/42 ({f(lm.get('local_unedited_abstain_rate'),4)})",
        ])
    A(md_table(["组", "总体正确", "总体Acc", "BA", "P", "R", "F1", "真图FP", "假图漏检",
                "假图弃权", "总体弃权", "局部正确", "局部Acc", "局部P", "局部R", "局部F1",
                "编辑图Tampered检出(18)", "未编辑局部FP(42)", "编辑局部弃权", "未编辑局部弃权"], rows))
    A("")
    rows = []
    for g in order:
        lm = groups[g]["local_metrics"]
        rows.append([
            groups[g]["label"],
            f"{lm.get('both_correct')}/60 ({f(lm.get('both_correct_rate'),4)})",
            f"{lm.get('local_measured_n')}/60 ({f(lm.get('local_measure_coverage'),4)})",
            f"{lm.get('local_measured_edited_n')}/18 ({f(lm.get('local_measured_coverage_edited'),4)})",
            f"{lm.get('local_measured_unedited_n')}/42 ({f(lm.get('local_measured_coverage_unedited'),4)})",
            f"{lm.get('local_correct_among_measured')}/{lm.get('local_measured_n')} ({f(lm.get('local_accuracy_among_measured'),4)})",
            f(lm.get("local_accuracy_among_measured_edited"), 4),
            f(lm.get("local_accuracy_among_measured_unedited"), 4),
        ])
    A(md_table(["组", "总体+局部同时正确", "局部专家实际测量覆盖率", "编辑图测量覆盖", "未编辑测量覆盖",
                "已测量样本局部正确率", "已测量编辑图局部Acc", "已测量未编辑局部Acc"], rows))
    A("")
    A("- 口径：总体Accuracy分母60（弃权/失败计不正确）；BA=(Recall+TNR)/2；Precision=TP/(TP+FP)；Recall=TP/全部36张Fake；局部Precision=局部TP/(局部TP+局部FP)，Recall=局部TP/18全部编辑图（弃权留分母），F1按两者计算；局部准确率=局部标签与真值完全一致/60；局部专家实际测量覆盖率=证据链中实际出现TruFor或PIM测量结果的样本比例。")
    A("")

    A("### 2.2 五数据集与四类分项")
    A("")
    rows = []
    for g in order:
        subs = groups[g]["subsets"]
        for ds in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
            x = subs.get(ds) or {}
            o = x.get("overall") or {}
            l = x.get("local") or {}
            rows.append([groups[g]["label"], ds, x.get("n"), o.get("correct"),
                         f(o.get("accuracy_with_abstain_denominator"), 4),
                         l.get("local_correct"), f(l.get("local_accuracy"), 4),
                         l.get("both_correct"), f(l.get("both_correct_rate"), 4),
                         l.get("local_tp"), l.get("local_fp"), l.get("local_abstain")])
    A(md_table(["组", "数据集", "n", "总体正确", "总体Acc", "局部正确", "局部Acc",
                "联合正确", "联合Acc", "局部TP", "局部FP", "局部弃权"], rows))
    A("")
    rows = []
    for g in order:
        subs = groups[g]["subsets"]
        for cat in ("real_unedited", "whole_image_generated", "real_base_edited", "generated_base_edited"):
            x = subs.get(cat) or {}
            o = x.get("overall") or {}
            l = x.get("local") or {}
            rows.append([groups[g]["label"], cat, x.get("n"), o.get("correct"),
                         f(o.get("accuracy_with_abstain_denominator"), 4),
                         l.get("local_correct"), f(l.get("local_accuracy"), 4),
                         l.get("local_tp"), l.get("local_fp"), l.get("local_abstain"),
                         o.get("abstain")])
    A(md_table(["组", "类别", "n", "总体正确", "总体Acc", "局部正确", "局部Acc",
                "局部TP", "局部FP", "局部弃权", "总体弃权"], rows))
    A("")

    A("### 2.3 空间定位（统一0..1000 bbox/mask口径，未输出按0计入18张编辑图）")
    A("")
    rows = []
    for g in order:
        sp = groups[g]["spatial"]
        tt = sp.get("true_tampered_localization") or {}
        ur = sp.get("uncertain_retained_edited") or {}
        nt = sp.get("not_tampered_edited") or {}
        rows.append([
            groups[g]["label"],
            f(sp.get("unified_all_edited_iou_bbox_mean_zero_imputed"), 4),
            f(sp.get("unified_all_edited_iou_mask_mean_zero_imputed"), 4),
            f(sp.get("unified_all_edited_bbox_hit_rate"), 4),
            f"n={tt.get('n')},有框={tt.get('with_region_n')},box={tt.get('bbox_count')},IoUb={f(tt.get('iou_bbox_mean_zero_imputed'),4)},IoUm={f(tt.get('iou_mask_mean_zero_imputed'),4)},hit={f(tt.get('bbox_hit_rate'),4)}",
            f"n={ur.get('n')},有框={ur.get('with_region_n')},box={ur.get('bbox_count')},IoUb={f(ur.get('iou_bbox_mean_zero_imputed'),4)},hit={f(ur.get('bbox_hit_rate'),4)}",
            f"n={nt.get('n')},有框={nt.get('with_region_n')}",
            sp.get("unedited_uncertain_with_retained_regions_n"),
            sp.get("edited_with_mask_n"),
        ])
    A(md_table(["组", "统一bbox IoU", "统一mask IoU", "统一命中率", "真正判Tampered定位",
                "Uncertain保留候选框(编辑图)", "Not tampered(编辑图)", "未编辑Uncertain保留框样本数", "编辑图有mask数"], rows))
    A("")
    A("- 统一指标沿用 `eval200_14142_common.regions_iou` / §14.157口径：对18张真编辑图取最匹配 suspicious_regions bbox，无有效框/未输出记0；命中为 best bbox IoU≥0.1。上表同时单列真正预测 Tampered 的定位与 Uncertain 状态下保留候选框，避免把候选框保留误当成确定定位。")
    A("")

    # 3 expert behavior / synthesis
    A("## 3. 专家自主调用、结案行为与 synthesis")
    A("")
    rows = []
    for g in order:
        c = groups[g]["calls"]
        rows.append([
            groups[g]["label"],
            f"{c['tool_calls']['probe']}/{c['tool_calls']['trufor']}/{c['tool_calls']['pim']}",
            f"P{c['first_tool_counts']['probe']}/T{c['first_tool_counts']['trufor']}/M{c['first_tool_counts']['pim']}",
            f"{c.get('distinct_expert_1_n')}/{c.get('distinct_expert_2_n')}/{c.get('distinct_expert_3_n')}"
            f" ({f(c.get('distinct_expert_1_rate'),3)}/{f(c.get('distinct_expert_2_rate'),3)}/{f(c.get('distinct_expert_3_rate'),3)})",
            f(c.get("mean_expert_calls_per_sample"), 3), f(c.get("model_turns_mean"), 3),
            f"{c.get('single_expert_call_n')}/60 ({f(c.get('single_expert_call_rate'),4)})",
            f"{c.get('pim_total_calls')}/{c.get('pim_first_n')}/{c.get('pim_after_other_expert_n')}/{c.get('pim_after_trufor_n')}",
            f"{c.get('last_check_samples_n')}/{c.get('last_check_total_checks')}/{c.get('last_check_followup_samples_n')}",
            f"{c.get('format_retries_total')}/{c.get('truncated_calls_total')}/{c.get('budget_exhausted_n')}/{c.get('verdict_validation_failed_n')}/{c.get('inference_failures_n')}",
            f"{c.get('synthesis_completed_n', (c.get('synthesis_status_counts') or {}).get('completed', 0))}/60",
        ])
    A(md_table(["组", "PROBE/TruFor/PIM", "首调P/T/M", "1/2/3不同专家数(比例)", "均值调用/图",
                "均值轮次", "单专家结案", "PIM 总/首调/有前序专家/在TruFor后",
                "LAST CHECK 样本/次数/补测样本", "重试/截断/预算/最终标签冲突/失败", "synthesis完成"], rows))
    A("")
    for g in order:
        c = groups[g]["calls"]
        A(f"- `{groups[g]['label']}`：调用序列 {json.dumps(c.get('order_patterns'), ensure_ascii=False)}；调用次数精确分布 {json.dumps(c.get('call_count_exact_distribution'), ensure_ascii=False)}；不同专家数分布 {json.dumps(c.get('distinct_expert_count_distribution'), ensure_ascii=False)}；PIM位置分布 {json.dumps(c.get('pim_position_counts'), ensure_ascii=False)}；LAST CHECK kind={json.dumps(c.get('last_check_kind_counts'), ensure_ascii=False)} after={json.dumps(c.get('last_check_after_check_counts'), ensure_ascii=False)} called_tools={json.dumps(c.get('last_check_called_tool_counts'), ensure_ascii=False)} unresolved={c.get('last_check_unresolved_n')}；verdict_validation status={json.dumps(c.get('verdict_validation_status_counts'), ensure_ascii=False)} failed={c.get('verdict_validation_failed_n')} local_downgrade={c.get('verdict_validation_local_downgrade_n')} 最终标签冲突不一致={c.get('final_label_inconsistent_n')}。")
    A("")
    rows = []
    for g in order:
        c = groups[g]["calls"]
        rows.append([
            groups[g]["label"],
            json.dumps(c.get("synthesis_status_counts"), ensure_ascii=False),
            c.get("synthesis_truncated_n"),
            f(c.get("synthesis_generated_tokens_mean"), 1),
            f(c.get("synthesis_generated_tokens_p50"), 1),
            c.get("synthesis_generated_tokens_max"),
            f(c.get("synthesis_elapsed_s_sum"), 2), f(c.get("synthesis_elapsed_s_mean"), 2),
            c.get("synthesis_retry_count_sum"), c.get("synthesis_call_attempts_sum"),
            c.get("synthesis_frozen_fields_preserved_n"),
            c.get("synthesis_evidence_chain_preserved_n"),
            json.dumps(c.get("synthesis_check_status_counts"), ensure_ascii=False),
            json.dumps(c.get("evidence_check_status_counts"), ensure_ascii=False),
            json.dumps(c.get("evidence_check_finding_kinds"), ensure_ascii=False),
        ])
    A(md_table(["组", "synthesis状态", "截断", "生成均值tok", "P50", "最大tok", "总耗时s", "均值s",
                "retry", "attempts", "冻结保持", "证据链保持", "synthesis_check", "evidence_check",
                "evidence_check问题类型"], rows))
    A("")
    A("- 独立 synthesis 使用与调查冻结的总体/局部标签、实际证据链一致；`synthesis_check`由既有检查器离线复核；`evidence_check`失败/问题只记录不修改本轮报告生成逻辑。")
    A("")

    # 4 performance
    A("## 4. 性能与资源对照")
    A("")
    A("### 4.1 墙钟、吞吐与会话延迟")
    A("")
    rows = []
    for g in order:
        p = groups[g]["performance"]
        out_wall = ((p.get("total_output_tokens") or 0) / p["service_wall_s"] if p.get("service_wall_s") else None)
        rows.append([
            groups[g]["label"], f(p.get("cold_start_s"), 1), f(p.get("startup_s"), 1),
            f(p.get("model_load_s_sum"), 1), f(p.get("service_wall_s"), 1),
            f(p.get("total_wall_s"), 1), f(p.get("images_per_hour_total_wall"), 2),
            f(p.get("images_per_hour_service_wall"), 2),
            f(p.get("amortized_wall_s_per_image"), 2), f(p.get("amortized_service_s_per_image"), 2),
            f(p.get("session_elapsed_mean_s"), 2), f(p.get("session_elapsed_p50_s"), 2),
            f(p.get("session_elapsed_p95_s"), 2), f(p.get("session_elapsed_max_s"), 2),
            f(p.get("session_elapsed_raw_mean_s"), 2), p.get("total_input_tokens"),
            p.get("total_output_tokens"), f(out_wall, 2), p.get("n_failures"),
        ])
    A(md_table(["组", "冷启动s", "启动/加载s", "模型加载合计s", "服务墙钟s", "总墙钟s", "图/h(总)",
                "图/h(服务)", "摊销s/图(总)", "摊销s/图(服务)", "会话均值s(口径)", "P50s", "P95s", "最大s",
                "原始均值s", "输入tok", "输出tok", "输出tok/s(服务)", "失败"], rows))
    A("")
    A("- 口径：A组两批分别加载模型一次，总墙钟=两批run_meta墙钟之和，`模型加载合计s`为两条首批record的model_load_s之和，`服务墙钟`列为两批总墙钟（无独立vLLM服务）；会话延迟按每批首个会话扣除该批model_load_s；B/C组冷启动=vLLM serve启动到/health就绪（含模型加载/编译/捕获），实际服务墙钟=从第一批子进程启动到第二批结束的连续服务区间，总墙钟=启动开始到第二批结束（含冷启动与批间间隔）；会话延迟为客户端观测墙钟，含服务端排队/批调度。")
    A("")
    A("### 4.2 调用阶段、吞吐、Prefix Cache 与硬件指标")
    A("")
    rows = []
    for g in order:
        p = groups[g]["performance"]
        vm = p.get("vllm_server_metrics") or {}
        agg = vm.get("server_aggregate") or {}
        ls = p.get("vllm_server_log_stats") or {}
        pc = p.get("prefix_cache") or {}
        rows.append([
            groups[g]["label"],
            f(p.get("gpu_prefill_tokens_per_s_approx"), 0),
            (f(agg.get("prefill_tokens_per_s_from_prefill_sum"), 0) if agg else "N/A"),
            f"{f(p.get('decode_tokens_per_s_median_call'),2)}/{f(p.get('decode_tokens_per_s_mean_call'),2)}",
            (f(agg.get("decode_tokens_per_s_from_decode_sum"), 2) if agg else "N/A"),
            f"{f(p.get('ttft_mean_s'),3)}/{f(p.get('ttft_p50_s'),3)}/{f(p.get('ttft_p95_s'),3)}",
            (f(agg.get("ttft_mean_s_server"), 3) if agg else "N/A"),
            p.get("investigation_calls_n"), p.get("synthesis_calls_n"),
            f(p.get("synthesis_elapsed_total_s_sum"), 1), f(p.get("synthesis_elapsed_mean_s"), 2),
            f(p.get("investigation_elapsed_total_s_sum"), 1),
            f"{f(p.get('gpu_util_mean'),1)}/{f(p.get('gpu_util_max'),0)}",
            f(p.get("gpu_mem_used_mb_max"), 0),
            f"{f(p.get('expert_timing_s_sum'),2)}/{f(p.get('expert_wait_s_sum'),2)}",
            f"{f(p.get('vision_encoder_s_sum'),2)}/{p.get('vision_encoder_calls_sum') if p.get('vision_encoder_calls_sum') is not None else 'N/A'}" if g == "A" else "N/A(vLLM)",
            f(p.get("processor_s_sum"), 2),
        ])
    A(md_table(["组", "client prefill约tok/s", "服务端prefill tok/s", "单请求decode中位/均值 tok/s",
                "服务端decode tok/s", "client TTFT均/P50/P95 s", "服务端TTFT均值s",
                "调查调用数", "synthesis调用数", "synthesis总s", "synthesis均值s", "调查调用耗时和s",
                "GPU util均/峰%", "GPU峰值MB", "专家耗时/等待s", "视觉编码s/次", "processor s"], rows))
    A("")
    rows = []
    for g in order:
        p = groups[g]["performance"]
        pc = p.get("prefix_cache") or {}
        vm = p.get("vllm_server_metrics") or {}
        agg = vm.get("server_aggregate") or {}
        sp = vm.get("prefix_cache_summary") or {}
        ls = p.get("vllm_server_log_stats") or {}
        rows.append([
            groups[g]["label"],
            (pc.get("reused_tokens") if pc else "N/A"),
            (pc.get("recomputed_tokens") if pc else "N/A"),
            (f(pc.get("hit_ratio"), 4) if pc else "N/A"),
            (f(pc.get("hit_ratio_non_first"), 4) if pc else "N/A"),
            (pc.get("first_call_reused_tokens_total") if pc else "N/A"),
            (f(sp.get("hit_ratio_server"), 4) if sp else "N/A"),
            f"{vm.get('mm_cache_hits_delta')}/{vm.get('mm_cache_queries_delta')}" if vm else "N/A",
            f"{vm.get('num_preemptions_delta')}" if vm else "N/A",
            (f(agg.get("queue_time_mean_s"), 4) if agg else "N/A"),
            (f"{ls.get('kv_cache_usage_pct_max')}/{ls.get('kv_cache_usage_pct_mean')}" if ls and ls.get("kv_cache_usage_pct_max") is not None else "N/A"),
            (f"{ls.get('running_max')}/{ls.get('running_mean_logged')}" if ls else "N/A"),
            (ls.get("waiting_max") if ls else "N/A"),
        ])
    A(md_table(["组", "复用tokens", "重算tokens", "命中率", "非首调命中率", "首调复用tokens",
                "服务端hit/queries", "mm cache命中/查询", "抢占", "服务端排队均值s",
                "KV峰值/均值%", "并发峰/均", "等待峰"], rows))
    A("")
    for g in ("B", "C"):
        p = groups[g]["performance"]
        vm = p.get("vllm_server_metrics") or {}
        agg = vm.get("server_aggregate") or {}
        A(f"- `{groups[g]['label']}` 服务端聚合：prompt_tokens={agg.get('prompt_tokens_total')}，generation_tokens={agg.get('generation_tokens_total')}，request_success={agg.get('request_success_total')}，prefill合计={f(agg.get('request_prefill_time_sum_s'),2)}s，decode合计={f(agg.get('request_decode_time_sum_s'),2)}s，queue合计={f(agg.get('request_queue_time_sum_s'),3)}s，prompt tok/s(服务墙钟)={f(agg.get('prompt_tokens_per_wall_s'),0)}，gen tok/s(服务墙钟)={f(agg.get('generation_tokens_per_wall_s'),2)}，e2e均值={f(agg.get('e2e_latency_mean_s_server'),3)}s。")
    A("")
    for g in order:
        p = groups[g]["performance"]
        lt = p.get("long_tail_top5") or []
        A(f"- `{groups[g]['label']}` 长尾样本Top5：" + "；".join(
            f"{short_sid(x.get('sample_id',''))} {f(x.get('elapsed_s'),1)}s calls={x.get('calls')} turns={x.get('turns')} ({x.get('verdict')}/{x.get('local')})" for x in lt))
    A("")
    A("- 说明：vLLM逐请求视觉编码耗时/次数未由OpenAI指标暴露，使用mm_cache与客户端processor耗时补充；A组视觉编码来自perf_calls字段。vLLM的prefill/decode服务端时间之和为各请求耗时之和（并发重叠），单请求decode速度与总墙钟产出tok/s需同时看。")
    A("")

    # 5 consistency
    A("## 5. 输入/视觉/证据与缓存一致性")
    A("")
    rows = []
    for g in ("B", "C"):
        ic = groups[g].get("input_consistency_vs_A") or {}
        ck = ic.get("first_call_checks") or {}
        ev = ic.get("evidence_consistency") or {}
        rows.append([groups[g]["label"], f"{ck.get('first_prompt_sha_equal',0)}/60",
                     f"{ck.get('first_input_tokens_equal',0)}/60", f"{ck.get('first_image_tokens_equal',0)}/60",
                     f"{ck.get('first_input_ids_sha16_equal',0)}/60", f"{ck.get('first_pixel_values_sha16_equal',0)}/60",
                     f"{ck.get('first_image_grid_thw_sha16_equal',0)}/60", f"{ck.get('first_mm_token_type_ids_sha16_equal',0)}/60",
                     f"{ev.get('consistent',0)}/{ev.get('samples_with_common_tools',0)}",
                     len(ic.get("mismatches") or []), len(ev.get("tool_set_differences") or []),
                     f"{ic.get('vllm_prompt_tokens_match_local_true')}/{ic.get('vllm_prompt_tokens_match_local_false')}/{ic.get('vllm_prompt_tokens_match_local_unknown')}"])
    A(md_table(["组", "首调prompt一致", "input_tokens", "image_tokens", "input_ids_sha",
                "pixel_sha", "grid_sha", "mm_type_sha", "同工具证据一致", "不一致项", "工具集差异样本",
                "vLLM prompt_tokens T/F/unk"], rows))
    bc = s.get("input_consistency", {}).get("B_vs_C") or {}
    A("")
    A(f"- B vs C 直接首调核对：prompt_sha一致 {bc.get('first_prompt_sha_equal',0)}/60，input_stats一致 {bc.get('first_input_stats_equal',0)}/60，同工具证据一致 {bc.get('evidence_common_consistent',0)} 样本。")
    if any((groups[g].get("input_consistency_vs_A") or {}).get("mismatches") for g in ("B", "C")):
        for g in ("B", "C"):
            mm = (groups[g].get("input_consistency_vs_A") or {}).get("mismatches") or []
            if mm:
                A(f"- `{groups[g]['label']}` 不一致明细：{json.dumps(mm[:20], ensure_ascii=False)}")
    A("- 三组共用同一 probe_cache 与 baseline60 TruFor/PIM cache（复制§14.158字节一致），所有组同图调用同专家应得相同证据值；上表同工具证据0差异即验证无缓存/测量异常。")
    A("")

    # 6 per-image diff summary
    A("## 6. 逐图差异概览（完整逐图见 `analysis/per_image.csv/json`、`changed_cases.json`）")
    A("")
    pair_labels = {"A_vs_B": "A → B", "A_vs_C": "A → C", "B_vs_C": "B → C"}
    rows = []
    for k in ("A_vs_B", "A_vs_C", "B_vs_C"):
        ps = (s.get("pairs") or {}).get(k) or {}
        su = ps.get("summary") or {}
        rows.append([pair_labels[k], ps.get("changed_n"),
                     su.get("overall_label_changed", 0), su.get("local_label_changed", 0),
                     su.get("edited_tampered_lost", 0), su.get("unedited_new_fp", 0),
                     su.get("expert_order_changed", 0), su.get("expert_count_changed", 0),
                     su.get("bbox_changed", 0)])
    A(md_table(["比较", "有变化样本", "总体改判", "局部改判", "编辑图Tampered丢失", "未编辑新增FP",
                "调用顺序变化", "调用次数变化", "定位框明显变化"], rows))
    A("")
    cc = load_json(OUT / "changed_cases.json", {}) or {}
    for k in ("A_vs_B", "A_vs_C", "B_vs_C"):
        changes = (cc.get(k) or {}).get("changed_samples") or []
        if not changes:
            continue
        A(f"### {pair_labels[k]} 变化样本（{len(changes)}）")
        A("")
        rows = []
        for c in changes:
            fd = c.get("first_divergence") or {}
            rows.append([
                short_sid(c["sample_id"]), f"{c.get('truth_overall')}/{c.get('truth_local')}",
                f"{c.get('a_verdict')}/{c.get('a_local')} [{','.join(c.get('a_order') or [])}] t{c.get('a_turns')}",
                f"{c.get('b_verdict')}/{c.get('b_local')} [{','.join(c.get('b_order') or [])}] t{c.get('b_turns')}",
                c.get("overall_change_class") or "-", c.get("local_change_class") or "-",
                f"call#{fd.get('first_diff_call_index')} (t{fd.get('a_turn')}→t{fd.get('b_turn')}, char@{fd.get('first_diff_char')})" if fd.get("first_diff_call_index") is not None else str(fd.get("classification")),
            ])
        A(md_table(["样本", "真值V/L", "前组", "后组", "总体变化类", "局部变化类", "第一次原始输出分歧"], rows))
        A("")

    # 7 synthesis/report quality summary
    A("## 7. synthesis 与报告质量复核概览")
    A("")
    for g in order:
        c = groups[g]["calls"]
        A(f"- `{groups[g]['label']}`：synthesis完成 {c.get('synthesis_completed_n', (c.get('synthesis_status_counts') or {}).get('completed', 0))}/60，截断 {c.get('synthesis_truncated_n')}，生成tok均值 {f(c.get('synthesis_generated_tokens_mean'),1)} / P50 {f(c.get('synthesis_generated_tokens_p50'),1)} / max {c.get('synthesis_generated_tokens_max')}，synthesis耗时合计 {f(c.get('synthesis_elapsed_s_sum'),1)}s / 均值 {f(c.get('synthesis_elapsed_s_mean'),2)}s；冻结字段保持 {c.get('synthesis_frozen_fields_preserved_n')}/60、证据链保持 {c.get('synthesis_evidence_chain_preserved_n')}/60；synthesis_check={json.dumps(c.get('synthesis_check_status_counts'), ensure_ascii=False)}；evidence_check={json.dumps(c.get('evidence_check_status_counts'), ensure_ascii=False)}，问题类型={json.dumps(c.get('evidence_check_finding_kinds'), ensure_ascii=False)}。")
        exs = c.get("evidence_check_finding_examples") or []
        if exs:
            for ex in exs[:10]:
                A(f"  - `{short_sid(ex.get('sample_id',''))}` [{ex.get('kind')}/{ex.get('source')}] {(ex.get('sentence') or '')[:120]} — {(ex.get('why') or '')[:160]}")
    A("")
    A("报告与最终标签/专家证据一致性、代表案例与人工复核详见后附 `review_notes.md`（或单独文件）。")
    A("")

    # 8 seven answers
    A("## 8. 七问明确回答")
    A("")
    pa = groups["A"]["performance"]
    pb = groups["B"]["performance"]
    pcg = groups["C"]["performance"]
    sp_total = round(pa["total_wall_s"] / pb["total_wall_s"], 3) if pb["total_wall_s"] else None
    sp_serv = round(pa["steady_wall_s"] / pb["service_wall_s"], 3) if pb["service_wall_s"] else None
    sc_total = round(pa["total_wall_s"] / pcg["total_wall_s"], 3) if pcg["total_wall_s"] else None
    sc_serv = round(pa["steady_wall_s"] / pcg["service_wall_s"], 3) if pcg["service_wall_s"] else None
    ba = groups["A"]["accuracy"]; bb = groups["B"]["accuracy"]; bc_ = groups["C"]["accuracy"]
    la = groups["A"]["local_metrics"]; lb = groups["B"]["local_metrics"]; lc = groups["C"]["local_metrics"]
    sa = groups["A"]["spatial"]; sb = groups["B"]["spatial"]; sc = groups["C"]["spatial"]
    A(f"1. **vLLM 并发4/并发6在60图上能否保持§14.160加速收益**：A总墙钟 {f(pa['total_wall_s'],1)}s（去模型加载稳态 {f(pa['steady_wall_s'],1)}s）；B vLLM c4 冷启动 {f(pb['cold_start_s'],1)}s、服务 {f(pb['service_wall_s'],1)}s、总墙钟 {f(pb['total_wall_s'],1)}s，相对A按总墙钟 **{f(sp_total,3)}×**（按实际运行墙钟(A去模型加载 **{f(pa['steady_wall_s'],1)}s** / B服务 **{f(pb['service_wall_s'],1)}s**) **{f(sp_serv,3)}×**）；C vLLM c6 冷启动 {f(pcg['cold_start_s'],1)}s、服务 {f(pcg['service_wall_s'],1)}s、总墙钟 {f(pcg['total_wall_s'],1)}s，相对A总墙钟 **{f(sc_total,3)}×**（按实际运行墙钟(A去模型加载 / C服务) **{f(sc_serv,3)}×**）。缓存命中与KV/显存/并发数据见§4.2；加速包含生成长度/调用路径差异（输出tok A={pa['total_output_tokens']}、B={pb['total_output_tokens']}、C={pcg['total_output_tokens']}；调用数 A={groups['A']['calls'].get('total_expert_calls')}、B={groups['B']['calls'].get('total_expert_calls')}、C={groups['C']['calls'].get('total_expert_calls')}；轮次 A={groups['A']['calls'].get('model_turns_total')}、B={groups['B']['calls'].get('model_turns_total')}、C={groups['C']['calls'].get('model_turns_total')}），不能把全部墙钟差归为纯后端加速。")
    A(f"2. **两种配置是否引起总体/局部判断能力退化**：总体正确 A {ba.get('overall_correct')}/60 (Acc {f(ba.get('overall_accuracy_with_abstain_denominator'),4)})、B {bb.get('overall_correct')}/60 ({f(bb.get('overall_accuracy_with_abstain_denominator'),4)})、C {bc_.get('overall_correct')}/60 ({f(bc_.get('overall_accuracy_with_abstain_denominator'),4)})；局部正确 A {la.get('local_correct')}/60 (Acc {f(la.get('local_accuracy'),4)}, P {f(la.get('local_precision'),4)}, R {f(la.get('local_recall'),4)}, F1 {f(la.get('local_f1'),4)})、B {lb.get('local_correct')}/60 (Acc {f(lb.get('local_accuracy'),4)}, P {f(lb.get('local_precision'),4)}, R {f(lb.get('local_recall'),4)}, F1 {f(lb.get('local_f1'),4)})、C {lc.get('local_correct')}/60 (Acc {f(lc.get('local_accuracy'),4)}, P {f(lc.get('local_precision'),4)}, R {f(lc.get('local_recall'),4)}, F1 {f(lc.get('local_f1'),4)})；编辑图Tampered检出率 A {la.get('local_detection_tp')}/18、B {lb.get('local_detection_tp')}/18、C {lc.get('local_detection_tp')}/18；未编辑局部FP率 A {la.get('local_fp')}/42、B {lb.get('local_fp')}/42、C {lc.get('local_fp')}/42；bbox IoU A {f(sa.get('unified_all_edited_iou_bbox_mean_zero_imputed'),4)}、B {f(sb.get('unified_all_edited_iou_bbox_mean_zero_imputed'),4)}、C {f(sc.get('unified_all_edited_iou_bbox_mean_zero_imputed'),4)}。**结论：是，均引起退化**：B总体-1、局部-4、编辑检出11→9、bbox .4608→.3627；C总体-4、局部-2、编辑检出11→9、未编辑FP2→3、总体弃权4→9、bbox .4608→.3921；C退化幅度大于B。详见§2/§6与review_notes逐案复核。")
    A(f"3. **并发6在12图上的局部优势能否在60图复现**：C局部正确 {lc.get('local_correct')}/60 vs B {lb.get('local_correct')}/60（差 {int(lc.get('local_correct') or 0)-int(lb.get('local_correct') or 0):+d}），局部TP/FP/弃权 B={lb.get('local_tp')}/{lb.get('local_fp')}/{lb.get('local_abstain')} vs C={lc.get('local_tp')}/{lc.get('local_fp')}/{lc.get('local_abstain')}，bbox IoU B={f(sb.get('unified_all_edited_iou_bbox_mean_zero_imputed'),4)} vs C={f(sc.get('unified_all_edited_iou_bbox_mean_zero_imputed'),4)}；**结论：未稳健复现为质量优势**：C局部正确虽比B高2张（36 vs34），但编辑检出同为9/18（低于A11）、未编辑FP3/42差于B1/42和A2/42、局部F1 .600低于B .643、整体正确48低于B51和A52；仅未编辑弃权12<16略低，同时C2批次波动/截断更明显。")
    A(f"4. **哪种配置更有利于局部检出、控制误报和减少弃权**：编辑检出 B {lb.get('local_detection_tp')}/18 vs C {lc.get('local_detection_tp')}/18（A {la.get('local_detection_tp')}/18）；未编辑FP B {lb.get('local_fp')}/42 vs C {lc.get('local_fp')}/42（A {la.get('local_fp')}/42）；编辑弃权 B {lb.get('local_edited_abstain')}/18 vs C {lc.get('local_edited_abstain')}/18；未编辑弃权 B {lb.get('local_unedited_abstain')}/42 vs C {lc.get('local_unedited_abstain')}/42；总体弃权 A/B/C={ba.get('overall_abstain')}/{bb.get('overall_abstain')}/{bc_.get('overall_abstain')}；局部专家测量覆盖 A/B/C={la.get('local_measure_coverage')}/{lb.get('local_measure_coverage')}/{lc.get('local_measure_coverage')}。**结论：A最优**（检出11/18、局部F1.710、整体/局部弃权结构最好）；B在vLLM中FP控制最优(1/42, Precision .900)但检出9/18、编辑弃权7/18；C检出9/18、FP3/42、Precision .750、总体弃权9/60最差；以质量优先不选C。")
    A(f"5. **专家自主调用及synthesis质量是否受到明显影响**：专家调用次数 A/B/C={groups['A']['calls'].get('total_expert_calls')}/{groups['B']['calls'].get('total_expert_calls')}/{groups['C']['calls'].get('total_expert_calls')}，首调分布 A={groups['A']['calls'].get('first_tool_counts')}、B={groups['B']['calls'].get('first_tool_counts')}、C={groups['C']['calls'].get('first_tool_counts')}，单专家比例 A/B/C={f(groups['A']['calls'].get('single_expert_call_rate'),4)}/{f(groups['B']['calls'].get('single_expert_call_rate'),4)}/{f(groups['C']['calls'].get('single_expert_call_rate'),4)}，PIM总调用 A/B/C={groups['A']['calls'].get('pim_total_calls')}/{groups['B']['calls'].get('pim_total_calls')}/{groups['C']['calls'].get('pim_total_calls')}，LAST CHECK触发样本 A/B/C={groups['A']['calls'].get('last_check_samples_n')}/{groups['B']['calls'].get('last_check_samples_n')}/{groups['C']['calls'].get('last_check_samples_n')}；synthesis完成 A/B/C={groups['A']['calls'].get('synthesis_completed_n')}/{groups['B']['calls'].get('synthesis_completed_n')}/{groups['C']['calls'].get('synthesis_completed_n')}，synthesis_check/evidence_check/问题类型见§3与§7。**结论：明显受影响**：PIM调用3→8/7、三专家样本3→8/7、格式重试6→9/13、截断5→8/12，synthesis耗时/长度增加且B/C evidence_check失败2/3（A0 failed但2 corrected），B存在虚构PIM陈述个例、C存在阈值/归属错误；synthesis完成59/60、60/60、59/60（A/C各1例invalid verdict跳过），冻结/证据链60/60；报告规则应用质量下降。")
    A("6. **综合准确率、定位、稳定性、速度和显存推荐哪种配置作为正式深判批量评测后端**：**推荐A（Transformers原始串行）**。按总体/局部判断、定位与稳定性优先于速度，A总体52/60、局部38/60、bbox .4608、F1 .7097均优于B/C，且无vLLM新引入的报告引用失败；B/C虽达3.624×/4.037×总墙钟加速及明显TTFT/prefill/并发收益，但准确率/局部检出/bbox/evidence_check/稳定性未达到保持要求。如仅用于非权威批量初筛且必须使用vLLM，B并发4相对优于C并发6（总体51 vs48、BA .847 vs.785、局部Precision .900 vs.750、FP1 vs3、总体弃权6 vs9、evidence_check failed2 vs3），但需人工复核与异常标记；C不推荐作为优先批量后端。")
    A("7. **是否具备合并main的条件**：**不具备**。本轮仅测评、未合main；B/C在60图上未保持A的准确率/局部定位/bbox/报告引用一致性，存在并发数值非确定性、C2批次波动、A/C各1例invalid verdict、B虚构PIM引用等问题；需先解决或约束这些质量缺陷并在60图（含重复运行）验证与A相当后，才具备讨论合并条件。正式默认继续A串行；分支只保留§14.161实验结果与代码，不合并main。详细结论见review_notes与KNOWN_ISSUES §AA。")
    A("")

    # 9 200/1000 estimates
    A("## 9. 200/1000图深判时间估算（基于60图实测摊销线性外推，估算非实测）")
    A("")
    rows = []
    for g in order:
        p = groups[g]["performance"]
        per_t = p.get("amortized_wall_s_per_image")
        per_s = (p.get("steady_wall_s", 0.0) / 60.0) if g == "A" else p.get("amortized_service_s_per_image")
        rows.append([
            groups[g]["label"], f(per_t, 2), f(per_t * 200 / 3600, 2), f(per_t * 1000 / 3600, 2),
            f(per_s, 2), f(per_s * 200 / 3600, 2), f(per_s * 1000 / 3600, 2),
            f(pa["total_wall_s"] / groups[g]["performance"]["total_wall_s"], 3) if groups[g]["performance"]["total_wall_s"] else None,
        ])
    A(md_table(["组", "摊销s/图(总)", "200图h(总)", "1000图h(总)", "摊销s/图(服务/去加载)",
                "200图h(服务)", "1000图h(服务)", "相对A总墙钟加速"], rows))
    A("")
    A("- 估算未实际运行200/1000图；总墙钟口径列含一次性冷启动/加载（大批量下被摊薄），服务口径列对A使用去模型加载稳态墙钟、对B/C使用连续服务墙钟；实际受数据集长度分布、长尾、专家缓存/在线耗时、KV/排队影响。")
    A("")

    review = OUT / "review_notes.md"
    if review.exists():
        A(review.read_text(encoding="utf-8").strip())
        A("")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
