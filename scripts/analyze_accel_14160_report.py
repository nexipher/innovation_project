#!/usr/bin/env python3
"""§14.160: render the deep inference acceleration 12-image report."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14160_20261220"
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


def group_label(name):
    return {
        "A_transformers_serial": "A Transformers 原始串行（同GPU基线，复用§14.157）",
        "B_transformers_c4": "B Transformers 并发4（复用§14.157）",
        "C_prefix_c1": "C Transformers 单流 + Prefix Cache",
        "D_vllm_c2_pc_on": "D vLLM 并发2 + Prefix Cache 开",
        "D_vllm_c4_pc_off": "D vLLM 并发4 + Prefix Cache 关（同并发对照）",
        "D_vllm_c4_pc_on": "D vLLM 并发4 + Prefix Cache 开（速度最佳主配置）",
        "D_vllm_c4_pc_on_real_experts": "D vLLM 并发4 + Prefix Cache 开 + 真实在线专家",
        "D_vllm_c6_pc_on": "D vLLM 并发6 + Prefix Cache 开",
    }.get(name, name)


def short_sid(sid: str) -> str:
    parts = sid.split("__")
    if len(parts) >= 3:
        return f"{parts[0]}__{parts[1][:26]}__{parts[2][:22]}"
    return sid[:55]


def main() -> int:
    s = load_json(OUT / "summary.json")
    if not s:
        raise SystemExit("run scripts/analyze_accel_14160.py first")
    groups = s["groups"]
    order = [n for n in s.get("group_order", []) if n in groups]
    pa = load_json(OUT / "prefix_analysis_14160.json", {}) or {}
    L = []
    A = L.append
    A("# §14.160 深判推理加速（Prefix Cache / vLLM / 连续批处理）12图对照报告")
    A("")
    A("- 分支 `codex/deep-inference-acceleration`（基于最新 main `c6a8d592`，未合并/修改 main）。沿用正式深判策略：Qwen3-VL-8B-Instruct `0c351dd0`、BF16、greedy、non-thinking、调查 max_new_tokens=2048 / 独立 synthesis=1024、PROBE/TruFor/PIM 权重阈值协议、系统提示/候选区域/证据分档/匿名路径/FIRST LOOK/LAST CHECK/结案规则/独立 synthesis 全不变；未迁入 §14.145–§14.155 策略实验，未量化/缩提示/减图片/减专家调用/取消报告。")
    A("- 样本：复用 §14.157 原12张代表样本（复制到 `samples_12.json`）。专家证据口径：A/B/C 与 D_prefix_on/off/c2/c6 共用同一 `probe_cache.json` 与 baseline60 TruFor/PIM 缓存目录；仅 `D_vllm_c4_pc_on_real_experts` 使用空缓存目录+空 probe_cache 强制真实在线专家。模型自主决定调用/结案。")
    A("- 参考组复用：A=`§14.157 baseline48/deep`（916.274s）、B=`optimized/deep_c4`（828.341s），同48GB RTX4090、同代码/提示/缓存/参数，按要求直接复用。")
    A("- 环境隔离：正式系统 Python 3.12.3/torch 2.5.1+cu124/transformers 5.14.0 未改动；vLLM 0.13.0 安装在独立 venv `/root/autodl-tmp/vllm_env_14160`（torch 2.9.0+cu128、transformers 4.57.6），服务端使用本地快照权重，`--served-model-name qwen3-vl-8b`。")
    A("")

    # 1. bottleneck
    tb = pa.get("time_budget") or {}
    pt = pa.get("totals") or {}
    cs = pa.get("cross_session_first_call") or {}
    if tb:
        A("## 1. 现有深判推理瓶颈（§14.157 48GB A组串行基线，精确 token 重建）")
        A("")
        rows = [
            ["调查调用 decode", f"{f(tb.get('investigation_decode_s'),1)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('investigation_decode'),2)}%", "60次调查调用生成解码"],
            ["调查调用 prefill/TTFT", f"{f(tb.get('investigation_ttft_s'),1)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('investigation_ttft'),2)}%", "含视觉编码与重复上下文"],
            ["独立 synthesis decode", f"{f(tb.get('synthesis_decode_s'),1)}s",
             f"{f(tb.get('synthesis_decode_s')/max(1,tb.get('wall_elapsed_s'))*100,2)}%", "12次独立报告生成"],
            ["独立 synthesis prefill", f"{f(tb.get('synthesis_ttft_s'),1)}s",
             f"{f(tb.get('synthesis_ttft_s')/max(1,tb.get('wall_elapsed_s'))*100,2)}%", ""],
            ["独立 synthesis 总阶段", f"{f(tb.get('synthesis_elapsed_s'),1)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('synthesis_total'),2)}%", "与调查分开计时"],
            ["视觉编码（调查+synthesis）", f"{f(tb.get('all_vision_s'),2)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('vision'),2)}%", "139+62次附图重复视觉前向"],
            ["processor（调查+synthesis）", f"{f(tb.get('all_processor_s'),2)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('processor'),2)}%", ""],
            ["控制器/专家/间隔残差", f"{f(tb.get('controller_expert_residual_s'),2)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('residual'),2)}%", "含专家 cache 查找/日志/控制器"],
            ["总 decode（调查+synthesis）", f"{f(tb.get('all_decode_s'),1)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('all_decode'),2)}%", "主瓶颈"],
            ["总 prefill/TTFT（调查+synthesis）", f"{f(tb.get('all_ttft_s'),1)}s",
             f"{f((tb.get('percent_of_wall') or {}).get('all_ttft_prefill'),2)}%", "Prefix Cache 可作用部分"],
            ["总墙钟", f"{f(tb.get('wall_elapsed_s'),1)}s", "100%", ""],
        ]
        A(md_table(["阶段", "耗时", "占总墙钟", "说明"], rows))
        A("")
        A(f"- 精确 token 重建（60次调查调用；processor 实际 token 序列校验 `validation_errors={pt.get('validation_errors')}`）：调查总输入 **{pt.get('total_input_tokens'):,}** tokens（均值 {pt.get('total_input_tokens')/60:,.1f}，含 synthesis 共72调用均值 {(pt.get('total_input_tokens')+116380)/72:,.1f}，最大调查输入35,131）。同会话相邻调用可安全复用前缀（逐 token 相同且图像块 grid/像素一致、不切半图像）**{pt.get('safe_reused_tokens'):,}** tokens，命中率 **{f(pt.get('hit_ratio_safe'),4)}**；排除12个冷启动首调后 **{f(pt.get('hit_ratio_non_first_calls'),4)}**（{pt.get('non_first_calls_reused_tokens'):,}/{pt.get('non_first_calls_input_tokens'):,}）。")
        A(f"- 跨会话首调公共安全系统提示前缀 **{cs.get('safe_system_prefix_tokens')}** tokens（截到首个图像 token 前；naive LCP {cs.get('naive_lcp_tokens')} tokens 包含相同 image placeholder id 但图像像素不同，不能直接跨会话复用）。")
        A(f"- 图像重复：调查阶段附图 {pt.get('image_attachments_total')} 次 vs 唯一图 {pt.get('unique_images_total')} 张（冗余 {pt.get('redundant_image_attachments')} 次，占 {f((pt.get('redundant_image_attachments') or 0)/max(1,pt.get('image_attachments_total') or 1)*100,1)}%）；图像 token 总计 {pt.get('image_tokens_total'):,}，其中在可复用前缀内 {pt.get('image_tokens_reused_in_prefix'):,}、新增后缀 {pt.get('image_tokens_new_in_suffix'):,}。")
        A(f"- “91.33% 重复前缀”来自 §14.157 的 `prefix_repeat_tokens_est=(prev_prompt+prev_generated)/current_input` 按72调用（含 synthesis）求和；synthesis 是独立新提示却继承调查的 prev 计数（repeat_est 289,244 > synthesis 输入 116,380），高估了实际可复用 token。按 token/图像/M-RoPE 一致性的精确调查前缀命中率为 **{f(pt.get('hit_ratio_safe'),4)}**（非首调 {f(pt.get('hit_ratio_non_first_calls'),4)}）；文本重复比例≠实际 KV 命中率≠理论加速上限。")
        A(f"- 单流上限：即使把全部 prefill/TTFT（{f(tb.get('all_ttft_s'),1)}s）清零，单流理论上限也只有 **{f(tb.get('theoretical_single_stream_if_all_prefill_zero_speedup'),3)}×**。瓶颈优先级：① 多会话 decode 并行/连续批处理（decode 占 {f((tb.get('percent_of_wall') or {}).get('all_decode'),2)}%）；② Prefix/KV cache 与长上下文重复 prefill（prefill 占 {f((tb.get('percent_of_wall') or {}).get('all_ttft_prefill'),2)}%）；③ 独立 synthesis（占 {f((tb.get('percent_of_wall') or {}).get('synthesis_total'),2)}%，可在连续批处理中重叠）；④ 视觉/processor（合计约2.99%）。")
        A("")

    # 2. configs
    A("## 2. 实验组与启动配置")
    A("")
    rows = []
    for name in order:
        g = groups[name]
        p = g["performance"]
        sc = g.get("server_config") or {}
        sl = sc.get("server_log_info") or {}
        rows.append([
            group_label(name), g.get("backend"), g.get("runtime"),
            g.get("concurrency"), "on" if g.get("prefix_cache_enabled_flag") else "off",
            g.get("real_experts"),
            (sc.get("max_model_len") if sc else "-"),
            (sc.get("gpu_memory_utilization") if sc else "-"),
            (sl.get("kv_cache_tokens") if sl else "-"),
            f(p.get("wall_total_s"), 1), f(p.get("server_startup_s"), 1),
        ])
    A(md_table(["组", "backend", "runtime", "并发", "Prefix Cache", "真实专家",
                "max_model_len", "gpu_mem_util", "vLLM KV tokens", "总墙钟s", "服务启动s"], rows))
    A("")
    vllm_cfg = [name for name in order if groups[name].get("backend") == "vllm_http"]
    if vllm_cfg:
        A("**vLLM 配置（run_meta/server command）**：")
        for name in vllm_cfg:
            sc = groups[name].get("server_config") or {}
            sl = sc.get("server_log_info") or {}
            A(f"- `{name}`：vllm={sc.get('vllm_version')}，dtype=BF16，enable_prefix_caching={sc.get('enable_prefix_caching')}，"
              f"max_model_len={sc.get('max_model_len')}，gpu_memory_utilization={sc.get('gpu_memory_utilization')}，"
              f"max_num_seqs={sc.get('max_num_seqs')}，max_num_batched_tokens={sc.get('max_num_batched_tokens')}，"
              f"limit_images={sc.get('limit_images')}，mm_processor_cache_gb={sc.get('mm_processor_cache_gb')}，"
              f"kv_cache_dtype={sc.get('kv_cache_dtype')}，enforce_eager={sc.get('enforce_eager')}；"
              f"attention={sl.get('attention_backend')}，KV缓存={sl.get('kv_cache_memory_gib')}GiB/{sl.get('kv_cache_tokens')} tokens，"
              f"block_size=16（/metrics cache_config_info），model_loading={sl.get('model_loading_gib')}GiB。")
        A("")
    A("- **max_model_len 调整记录**：初次 D 使用 `40960`（为原始最大35131+2048留余量）。并发 rollout 因 vLLM 数值路径漂移产生更长合法轨迹，`D_vllm_c4_pc_on` 第1次尝试/`D_vllm_c6_pc_on` 第1次尝试出现 HTTP 400：`decoder prompt (length 42137) > maximum model length 40960`。模型原生 `text_config.max_position_embeddings=262144`，故统一改为 `65536`（仅提高上下文上限，不改策略/输入/token 生成参数；KV 池仍按显存固定为130,720 tokens），重跑全部 D 组 12/12 完成；失败与旧尝试完整保留在 `attempts/`。")
    A("- **smoke 验证**：新后端先用 `samples_smoke_long_short.json`（长多专家样本 `autosplice__51724__authentic`，3专家/基线6轮；短样本 `autosplice__44747__edited`，4轮）验证：2/2、0 失败，服务启动42.1s、服务墙钟77.2s（含启动119.3s），逐调用 `prompt_tokens` 与服务端完全一致，vLLM prefix hits 68,320/98,940 tokens，GPU 峰值37.7GB；产物在 `smoke/D_smoke_vllm_c1/`。")
    A("")

    # 3. performance
    A("## 3. 性能对照（12图）")
    A("")
    rows = []
    for name in order:
        g = groups[name]
        p = g["performance"]
        out_wall = ((p.get("total_output_tokens") or 0) / p["wall_service_s"]
                    if p.get("wall_service_s") else None)
        rows.append([
            group_label(name), f(p.get("wall_total_s"), 1), f(p.get("wall_service_s"), 1),
            f(p.get("server_startup_s"), 1), f(p.get("images_per_hour_total_wall"), 2),
            f(p.get("amortized_wall_s_per_image"), 2), f(p.get("session_elapsed_mean_s"), 2),
            f(p.get("session_elapsed_p50_s"), 2), f(p.get("session_elapsed_p95_s"), 2),
            p.get("total_input_tokens"), p.get("total_output_tokens"), f(out_wall, 2),
            p.get("n_failures"),
        ])
    A(md_table(["组", "总墙钟s", "服务墙钟s", "启动s", "图/h(按总墙钟)", "摊销s/图",
                "会话均值s", "P50s", "P95s", "输入tok", "输出tok", "输出tok/s(总墙钟)", "失败"], rows))
    A("")
    rows = []
    for name in order:
        g = groups[name]
        p = g["performance"]
        vm = p.get("vllm_server_metrics") or {}
        agg = vm.get("server_aggregate") or {}
        gs = p.get("gpu_summary") or {}
        rows.append([
            group_label(name),
            f"{f(p.get('ttft_mean_s'),3)}/{f(p.get('ttft_p95_s'),3)}",
            (f(agg.get("prefill_tokens_per_s_from_prefill_sum"), 0) if agg else f(p.get("gpu_prefill_tokens_per_s_approx"), 0)),
            (f(agg.get("ttft_mean_s_server"), 3) if agg else "N/A"),
            (f(agg.get("queue_time_mean_s"), 4) if agg else "N/A"),
            f(p.get("decode_tokens_per_s_mean_call"), 2),
            f(p.get("synthesis_elapsed_total_s_sum"), 1),
            f(p.get("investigation_elapsed_total_s_sum"), 1),
            f"{f(p.get('gpu_util_mean'),1)}/{f(gs.get('gpu_util_max'),0)}",
            f(p.get("gpu_mem_used_mb_max"), 0),
            (f"{f(p.get('vision_encoder_s_sum'),2)}/{p.get('vision_encoder_calls_sum') if p.get('vision_encoder_calls_sum') is not None else 'N/A'}"
             if g.get("backend") != "vllm_http" else "N/A(vLLM无逐请求视觉计时；见mm cache)"),
            f(p.get("processor_s_sum"), 2),
            f"{f(p.get('expert_timing_s_sum'),1)}/{f(p.get('expert_wait_s_sum'),1)}",
        ])
    A(md_table(["组", "client TTFT均/P95 s", "prefill约tok/s", "服务TTFT均值s", "服务排队均值s",
                "单请求decode tok/s", "synthesis总s", "调查调用耗时和s", "GPU util均/峰%",
                "GPU显存峰值MB", "视觉编码s/次数", "processor s", "专家耗时/等待s"], rows))
    A("")
    A("- 口径：vLLM 总墙钟=服务墙钟+一次性服务启动（模型加载/编译/捕获）；A/B/C 墙钟按原运行方式含加载或 per-sample 释放。会话延迟口径沿用 §14.157（baseline 首样本扣一次性模型加载；并发会话含队列/批调度等待）。`单请求decode tok/s` 为各请求 decode 速率均值；并发总量以 `输出tok/s(总墙钟)` 为准。vLLM 的 `synthesis总s` / `调查调用耗时和s` 是并发请求耗时之和（重叠，不等于墙钟）。")
    A("- vLLM 请求内视觉编码耗时/次数未通过 OpenAI 指标暴露；以服务端 `mm_cache_queries/hits` 和客户端本地 processor 耗时补充。Baseline/C 记录客户端 `vision_encoder_s/calls`（C 通过缓存避免重复视觉前向：49 calls / 10.43s）。")
    A("")

    A("### 3.1 Prefix Cache、KV 容量与并发服务指标")
    A("")
    rows = []
    for name in order:
        g = groups[name]
        p = g["performance"]
        pc = p.get("prefix_cache") or {}
        vm = p.get("vllm_server_metrics") or {}
        ls = p.get("vllm_server_log_stats") or {}
        ratio = (f(pc.get("hit_ratio"), 4) if pc and pc.get("hit_ratio") is not None else "N/A")
        nf = (f(pc.get("hit_ratio_non_first"), 4) if pc and pc.get("hit_ratio_non_first") is not None else "N/A")
        rows.append([
            group_label(name),
            "on" if g.get("prefix_cache_enabled_flag") else "off",
            (pc.get("reused_tokens") if pc else "N/A"),
            (pc.get("recomputed_tokens") if pc else "N/A"),
            ratio, nf,
            (pc.get("first_call_reused_tokens_total") if pc and pc.get("first_call_reused_tokens_total") is not None else "N/A"),
            ((vm.get("prefix_cache_summary") or {}).get("hit_ratio_server") if vm else "N/A"),
            (f"{vm.get('prompt_tokens_match_local_true')}/{vm.get('prompt_tokens_match_local_false')}/{vm.get('prompt_tokens_match_local_unknown')}" if vm else "N/A"),
            (f"{ls.get('kv_cache_usage_pct_max')}/{ls.get('kv_cache_usage_pct_mean')}" if ls and ls.get("kv_cache_usage_pct_max") is not None else "N/A"),
            (f"{ls.get('running_max')}/{ls.get('running_mean_logged')}" if ls else "N/A"),
            (ls.get("waiting_max") if ls else "N/A"),
        ])
    A(md_table(["组", "缓存开关", "复用tokens", "重算tokens", "命中率", "非首调命中率",
                "vLLM首调复用tokens", "服务端hit/queries比", "prompt token T/F/unk",
                "KV使用峰/均%", "并发峰/均", "等待峰"], rows))
    A("")
    A("- C组为**会话内** TF prefix cache：72次调用复用740,345 / 1,155,508 tokens（64.07%；非首调72.06%），新视觉块126次，KV估算峰值6.522GB，裁剪/重算415,163 tokens。")
    A("- vLLM 每请求通过 `--enable-prompt-tokens-details` 返回 `prompt_tokens_details.cached_tokens`（vLLM在0时省略字段，按0计）；服务端 Prometheus `prefix_cache_queries_total/hits_total` 为 token 口径，两者吻合。跨会话公共系统提示（9,535 tokens）在 vLLM 全局块缓存中也被首调复用（5个D组首调复用合计均104,720 tokens）。")
    A("- vLLM KV 池固定130,720 tokens（0.78 util，17.95GiB；真实专家运行0.70 util，14.16GiB/103,120 tokens）。所有D组 `num_preemptions_total=0`；`D_vllm_c4_pc_off` KV峰值80.6%、等待峰2；开启缓存时c4峰值56.7%、等待峰0。")
    A("")
    rows = []
    for name in vllm_cfg:
        p = groups[name]["performance"]
        vm = p.get("vllm_server_metrics") or {}
        agg = vm.get("server_aggregate") or {}
        rows.append([
            group_label(name),
            agg.get("prompt_tokens_total"), agg.get("generation_tokens_total"),
            agg.get("request_success_total"),
            f(agg.get("request_prefill_time_sum_s"), 2), f(agg.get("request_decode_time_sum_s"), 2),
            f(agg.get("request_queue_time_sum_s"), 3),
            f(agg.get("prefill_tokens_per_s_from_prefill_sum"), 0),
            f(agg.get("decode_tokens_per_s_from_decode_sum"), 2),
            f(agg.get("prompt_tokens_per_wall_s"), 0), f(agg.get("generation_tokens_per_wall_s"), 2),
            f"{vm.get('mm_cache_hits_delta')}/{vm.get('mm_cache_queries_delta')}",
            vm.get("num_preemptions_delta"),
        ])
    A(md_table(["组", "server prompt tok", "server gen tok", "成功请求", "prefill时间和s",
                "decode时间和s", "queue和s", "prefill tok/s", "decode tok/s", "prompt tok/s(墙钟)",
                "gen tok/s(墙钟)", "mm cache命中/查询", "抢占"], rows))
    A("")

    # 4 accuracy
    A("## 4. 效果与定位指标")
    A("")
    rows = []
    for name in order:
        g = groups[name]
        a = g["accuracy"]
        rows.append([
            group_label(name), f"{a.get('overall_correct')}/{a.get('n')}",
            f(a.get("overall_correct_rate"), 4), f(a.get("overall_accuracy_with_abstain_denominator"), 4),
            f(a.get("overall_balanced_accuracy"), 4), f(a.get("overall_precision"), 4),
            f(a.get("overall_recall"), 4), f(a.get("overall_f1"), 4),
            a.get("overall_abstain"), f"{a.get('local_correct')}/{a.get('n')}",
            f(a.get("local_correct_rate"), 4), f"{a.get('both_correct')}/{a.get('n')}",
            f"{a.get('local_detection_tp')}/{a.get('edited_n')}",
            f"{a.get('local_false_positive_fp')}/{a.get('unedited_n')}",
            f"{a.get('local_abstain')}", f(a.get("iou_bbox_mean_zero_imputed"), 4),
            f(a.get("iou_mask_mean_zero_imputed"), 4), f(a.get("iou_bbox_hit_rate"), 3),
        ])
    A(md_table(["组", "总体正确", "总体Acc", "Acc(弃权分母)", "BA", "Precision", "Recall", "F1",
                "总体弃权", "局部正确", "局部Acc", "两项同时", "局部TP/编辑", "局部FP/未编辑",
                "局部弃权", "bbox IoU", "mask IoU", "bbox命中率"], rows))
    A("")
    A("- 定位/IoU口径与 §14.157 一致：4张编辑图用 eval200 mask/regions_iou，无预测或缺失计1个0；`local_manipulation=Uncertain` 计入局部弃权；总体/局部正确均把弃权视为不正确。A（原始串行）总体11/12、局部9/12、局部检出4/4、未编辑FP0/8（其中3张局部弃权）、bbox IoU0.6184。")
    A("")
    A("### 4.1 逐图结果（Verdict / Local，调用顺序，轮次）")
    A("")
    pi = load_json(OUT / "per_image.json", []) or []
    disp_groups = [n for n in ["A_transformers_serial", "C_prefix_c1", "D_vllm_c2_pc_on",
                               "D_vllm_c4_pc_off", "D_vllm_c4_pc_on",
                               "D_vllm_c4_pc_on_real_experts", "D_vllm_c6_pc_on"] if n in groups]
    short_labels = {"A_transformers_serial": "A", "C_prefix_c1": "C",
                    "D_vllm_c2_pc_on": "D c2 on", "D_vllm_c4_pc_off": "D c4 off",
                    "D_vllm_c4_pc_on": "D c4 on", "D_vllm_c4_pc_on_real_experts": "D c4 real",
                    "D_vllm_c6_pc_on": "D c6 on"}
    rows = []
    for r in pi:
        row = [short_sid(r["sample_id"]), f"{r['truth_label']}/{r['truth_local']}"]
        for gn in disp_groups:
            v = r.get(f"{gn}_verdict")
            lo = r.get(f"{gn}_local")
            ord_s = r.get(f"{gn}_order") or "-"
            t = r.get(f"{gn}_turns")
            row.append(f"{v}/{lo} [{ord_s}] t{t}")
        rows.append(row)
    A(md_table(["样本", "真值 V/L"] + [short_labels[g] for g in disp_groups], rows))
    A("")
    A("完整逐图明细（含重试/截断/输入输出 token/bboxes/改判分类）见 `analysis/per_image.csv` 与 `per_image.json`。")
    A("")

    # 5 calls/synthesis
    A("## 5. 专家调用、轮次、失败与 synthesis")
    A("")
    rows = []
    for name in order:
        g = groups[name]
        c = g["calls"]
        rows.append([
            group_label(name),
            c["tool_calls"]["probe"], c["tool_calls"]["trufor"], c["tool_calls"]["pim"],
            f(c.get("mean_expert_calls_per_sample"), 3),
            f"P{c['first_tool_counts']['probe']}/T{c['first_tool_counts']['trufor']}/M{c['first_tool_counts']['pim']}",
            f"{c.get('single_expert_call_n')}/12", c.get("model_turns_total"),
            f(c.get("model_turns_mean"), 3), c.get("format_retries_total"),
            c.get("truncated_calls_total"), c.get("budget_exhausted_n"),
            c.get("inference_failures_n"), c.get("protocol_violations_total"),
            f"{c.get('synthesis_completed_n')}/12", c.get("synthesis_frozen_fields_preserved_n"),
            c.get("synthesis_evidence_chain_preserved_n"),
            c.get("verdict_validation_failed_n"),
        ])
    A(md_table(["组", "PROBE", "TruFor", "PIM", "均值调用/图", "首调P/T/M", "单专家",
                "轮次合计", "轮次均值", "格式重试", "截断", "预算耗尽", "推理失败", "协议违规",
                "synthesis完成", "冻结保持", "证据链保持", "verdict校验失败"], rows))
    A("")
    for name in order:
        g = groups[name]
        c = g["calls"]
        p = g["performance"]
        A(f"- `{group_label(name)}`：调用序列 {json.dumps(c.get('order_patterns'), ensure_ascii=False)}；"
          f"halting={json.dumps(c.get('halting_reason_counts'), ensure_ascii=False)}；"
          f"evidence_check={json.dumps(c.get('evidence_check_status_counts'), ensure_ascii=False)}；"
          f"synthesis_check={json.dumps(c.get('synthesis_check_counts'), ensure_ascii=False)}；"
          f"专家计时和={f(p.get('expert_timing_s_sum'),3)}s/等待={f(p.get('expert_wait_s_sum'),3)}s。")
    A("")
    A("- vLLM 组出现少量 `evidence_check_status=failed`（c2 2张、c4_off 1张、real 1张、c6 2张），原因均为并发数值漂移下模型结案文字中的**表述缺陷**（如把 TruFor 候选 c1 的 reliability 0.396 误归到 c2/c3、把 0.53 等证据数值写成规则阈值、或引用未执行的 PIM 假设结果），而非专家测量/输入/证据链错误；所有组 `synthesis_status=completed` 12/12、`synthesis_check=pass` 12/12、冻结字段保持12/12、证据链保持12/12、0 预算耗尽、0 推理失败。")
    A("")

    # 6 behavior & input consistency
    A("## 6. 逐图行为变化与输入/证据一致性（相对 A 原始串行）")
    A("")
    rows = []
    for name in order:
        if name == "A_transformers_serial":
            continue
        g = groups[name]
        b = g.get("behavior_vs_A") or {}
        cats = b.get("category_counts") or {}
        rows.append([
            group_label(name), b.get("n_any_behavior_field_changed"),
            cats.get("overall_label", 0), cats.get("local_label", 0), cats.get("bbox", 0),
            cats.get("expert_order", 0), cats.get("expert_count", 0),
            cats.get("model_turns", 0), cats.get("first_tool", 0),
            cats.get("synthesis_status", 0), f"{b.get('n_exact_raw_equal')}/12",
        ])
    A(md_table(["组", "任意行为字段变化", "总体标签", "局部标签", "bbox", "专家顺序", "专家次数",
                "模型轮次", "首工具", "synthesis状态", "raw完全一致"], rows))
    A("")
    for name in order:
        if name == "A_transformers_serial":
            continue
        b = groups[name].get("behavior_vs_A") or {}
        if b.get("overall_label_changes"):
            A(f"- `{group_label(name)}` 总体改判：{json.dumps(b.get('overall_label_changes'), ensure_ascii=False)}")
        if b.get("local_label_changes"):
            A(f"- `{group_label(name)}` 局部改判：{json.dumps(b.get('local_label_changes'), ensure_ascii=False)}")
    A("")
    rows = []
    for name in order:
        if name == "A_transformers_serial":
            continue
        ic = groups[name].get("input_consistency_vs_A") or {}
        ck = ic.get("first_call_checks") or {}
        ev = ic.get("evidence_consistency") or {}
        rows.append([
            group_label(name),
            f"{ck.get('first_prompt_sha_equal',0)}/12",
            f"{ck.get('first_input_tokens_equal',0)}/12",
            f"{ck.get('first_image_tokens_equal',0)}/12",
            f"{ck.get('first_input_ids_sha16_equal',0)}/12",
            f"{ck.get('first_pixel_values_sha16_equal',0)}/12",
            f"{ck.get('first_image_grid_thw_sha16_equal',0)}/12",
            f"{ck.get('first_mm_token_type_ids_sha16_equal',0)}/12",
            f"{ev.get('consistent',0)}/{ev.get('samples_with_common_tools',0)}",
            len(ic.get("mismatches") or []),
            len(ev.get("tool_set_differences") or []),
            f"{ic.get('vllm_prompt_tokens_match_local_true')}/{ic.get('vllm_prompt_tokens_match_local_false')}/{ic.get('vllm_prompt_tokens_match_local_unknown')}" if groups[name].get("backend") == "vllm_http" else "N/A",
        ])
    A(md_table(["组", "首调prompt一致", "input_tokens一致", "image_tokens一致", "input_ids_sha一致",
                "pixel_sha一致", "grid_sha一致", "mm_type_sha一致", "同工具证据一致/可比",
                "输入不一致项数", "工具集差异样本数", "vLLM prompt token T/F/unk"], rows))
    A("")
    A("- 所有组首调 prompt 文本、input_tokens、image_tokens、附图数、input_ids SHA、pixel_values SHA、image_grid_thw SHA、mm_token_type_ids SHA 与 A 逐项 12/12 完全一致；vLLM 服务端 `prompt_tokens` 与实际本地 processor token 数逐调用完全相等（0 不一致、0 未知），且隔离 vLLM venv 中 transformers 4.57.6 processor 与正式环境 5.14.0 对同一图/提示输出完全相同的 input_ids/pixel_values SHA。说明不存在图像预处理/提示/视觉协议差异。")
    A("- 同工具证据链值（support 与 raw_metric）在 12/12 可比样本上 0 不一致；差异仅在模型路径选择导致调用工具集合不同（如额外调用 PIM、省略 PROBE），反映模型自主决策与数值轨迹漂移，不是专家测量变化。")
    A("")
    var = s.get("vllm_greedy_variability") or {}
    if var:
        A("### 6.1 vLLM greedy 并发轨迹敏感性（同一输入在5个匹配D组间的变化）")
        A("")
        A(f"- 跨最终5个D配置（c2_on/c4_off/c4_on/c4_real/c6_on，temperature=0、同模型/输入/证据缓存），"
          f"**{var.get('samples_with_any_variation')}/12** 样本至少一个行为字段变化："
          f"`{json.dumps(var.get('sample_counts_varied'), ensure_ascii=False)}`（bbox计数含理由文字变化；仅坐标变化样本数见下）。"
          "说明即使 greedy，连续批处理组批形状/前缀块填充/注意力 kernel 数值路径也会改变极少数 greedy token 选择，随后沿协议轨迹放大。")
        A("")
        rows = []
        for d in var.get("details") or []:
            vf = d.get("varied_fields") or {}
            rows.append([short_sid(d["sample_id"]),
                         ",".join(k for k in vf if k != "bboxes") or "-",
                         "bbox文字" if "bboxes" in vf else "-",
                         json.dumps({k: vf[k] for k in ("verdict", "local") if k in vf}, ensure_ascii=False)])
        A(md_table(["样本", "变化字段(非bbox)", "bbox变化", "verdict/local变化"], rows))
        A("")
    A("")

    # 7 answers
    A("## 7. 结论：明确回答七个问题")
    A("")
    ga = groups.get("A_transformers_serial") or {}
    pa_wall = (ga.get("performance") or {}).get("wall_total_s") or 0
    pa_srv = (ga.get("performance") or {}).get("wall_service_s") or pa_wall

    def speed(name, key="wall_total_s"):
        p = (groups.get(name) or {}).get("performance") or {}
        base = pa_wall if key == "wall_total_s" else pa_srv
        w = p.get(key) or 0
        return round(base / w, 3) if w else None

    A(f"1. **瓶颈在哪里**：A 组墙钟 {f(tb.get('wall_elapsed_s'),1)}s 中，decode {f(tb.get('all_decode_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('all_decode'),2)}%）、prefill/TTFT {f(tb.get('all_ttft_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('all_ttft_prefill'),2)}%）、独立 synthesis 阶段 {f(tb.get('synthesis_elapsed_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('synthesis_total'),2)}%）、视觉 {f(tb.get('all_vision_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('vision'),2)}%）、processor {f(tb.get('all_processor_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('processor'),2)}%）、控制器/专家/间隔残差 {f(tb.get('controller_expert_residual_s'),1)}s（{f((tb.get('percent_of_wall') or {}).get('residual'),2)}%）。**主瓶颈是多会话 decode 并行（连续批处理），其次才是重复 prefill/长上下文与 synthesis。**")
    pc = groups.get("D_vllm_c4_pc_on", {}).get("performance", {}).get("prefix_cache") or {}
    pcon = groups.get("D_vllm_c4_pc_on", {}).get("performance", {})
    pcoff = groups.get("D_vllm_c4_pc_off", {}).get("performance", {})
    A(f"2. **Prefix Cache 可复用多少、独立收益如何**：精确调查总输入 {pt.get('total_input_tokens'):,} tokens 中安全前缀可复用 {pt.get('safe_reused_tokens'):,}（**{f(pt.get('hit_ratio_safe'),4)}**；非首调 **{f(pt.get('hit_ratio_non_first_calls'),4)}**），跨会话安全系统提示 **{cs.get('safe_system_prefix_tokens')}** tokens；调查附图 139 次、唯一图 62 张（冗余77次）。"
      f"Transformers 会话内前缀缓存 C 组实际命中 {f((groups.get('C_prefix_c1',{}).get('performance',{}).get('prefix_cache') or {}).get('hit_ratio'),4)}（非首调 {f((groups.get('C_prefix_c1',{}).get('performance',{}).get('prefix_cache') or {}).get('hit_ratio_non_first'),4)}），TTFT/prefill 降低但单流 decode 占主导且数值漂移增加轨迹长度，C 总墙钟 {f(groups.get('C_prefix_c1',{}).get('performance',{}).get('wall_total_s'),1)}s（{f(speed('C_prefix_c1'),3)}×，未加速）。"
      f"vLLM 侧独立开关同并发对照：c4 on vs c4 off，缓存命中 **{f(pc.get('hit_ratio'),4)}**（服务端 hits/queries {f((pcon.get('vllm_server_metrics') or {}).get('prefix_cache_summary',{}).get('hit_ratio_server'),4)}，首调跨会话复用 {pc.get('first_call_reused_tokens_total',0):,} tokens），"
      f"服务端 prefill 总时间 {f((pcon.get('vllm_server_metrics') or {}).get('server_aggregate',{}).get('request_prefill_time_sum_s'),1)}s vs {f((pcoff.get('vllm_server_metrics') or {}).get('server_aggregate',{}).get('request_prefill_time_sum_s'),1)}s，TTFT均值 {f(pcon.get('ttft_mean_s'),3)}s vs {f(pcoff.get('ttft_mean_s'),3)}s，服务墙钟 {f(pcon.get('wall_service_s'),1)}s vs {f(pcoff.get('wall_service_s'),1)}s（**{f(pcoff.get('wall_service_s',0)/max(1,pcon.get('wall_service_s',1)),3)}× 独立收益**；墙钟含轨迹/输出长度差异，prefill/TTFT 是更干净的缓存收益指标）。")
    A("3. **vLLM / 连续批处理收益**：")
    for name in vllm_cfg:
        p = groups[name]["performance"]
        A(f"   - `{group_label(name)}`：总墙钟 {f(p.get('wall_total_s'),1)}s（服务 {f(p.get('wall_service_s'),1)}s + 启动 {f(p.get('server_startup_s'),1)}s），相对 A 串行 **{f(speed(name),3)}×**（服务墙钟 **{f(speed(name,'wall_service_s'),3)}×**），相对 B Transformers c4 **{f(((groups.get('B_transformers_c4') or {}).get('performance',{}).get('wall_total_s') or 0)/(p.get('wall_total_s') or 1),3) if groups.get('B_transformers_c4') else 'N/A'}×**；"
          f"吞吐 {f(p.get('images_per_hour_total_wall'),1)} 图/h，输出 {f((p.get('total_output_tokens') or 0)/max(1,p.get('wall_service_s')),2)} tok/s(总墙钟)，单请求 decode {f(p.get('decode_tokens_per_s_mean_call'),2)} tok/s，TTFT均值 {f(p.get('ttft_mean_s'),3)}s，GPU util均值 {f(p.get('gpu_util_mean'),1)}%，显存峰值 {f(p.get('gpu_mem_used_mb_max'),0)}MB，抢占 {((p.get('vllm_server_metrics') or {}).get('num_preemptions_delta'))}。")
    A(f"   - 并发曲线：c2 {f(speed('D_vllm_c2_pc_on'),3)}×（服务 {f(speed('D_vllm_c2_pc_on','wall_service_s'),3)}×）→ c4 **{f(speed('D_vllm_c4_pc_on'),3)}×（服务 {f(speed('D_vllm_c4_pc_on','wall_service_s'),3)}×）最优** → c6 {f(speed('D_vllm_c6_pc_on'),3)}×（服务 {f(speed('D_vllm_c6_pc_on','wall_service_s'),3)}×，受数值轨迹漂移/长尾样本与高并发竞态影响反而回落）。")
    A(f"4. **最佳平衡配置**：速度最优为 `D_vllm_c4_pc_on`（vLLM 0.13.0、并发4、Prefix Cache 开、max_model_len=65536、max_num_batched_tokens=8192、gpu_memory_utilization=0.78、BF16/greedy）：**总墙钟加速 {f(speed('D_vllm_c4_pc_on'),3)}×、服务墙钟 {f(speed('D_vllm_c4_pc_on','wall_service_s'),3)}×、143.1 图/h、摊销25.2s/图**；12图总体11/12与A相同，但局部8/12 vs 9/12、bbox IoU 0.4759 vs 0.6184（1张编辑图局部漏检且无bbox），且 evidence_check 12/12 通过。若要求12图定位指标不低于/优于A：`D_vllm_c6_pc_on` 局部10/12、bbox 0.6184 但总墙钟285.7s（2.80×）且样本长尾明显（Adobe 263.6s）；真实在线专家 `D_vllm_c4_pc_on_real_experts` 局部9/12、bbox 0.6184、总墙钟322.4s（2.51×）、显存峰值48.75GB（余量仅约0.4GB），更适合作为质量验证/保守配置。考虑到 greedy 轨迹在并发批次下非确定（5个D配置11/12样本有字段变化），推荐 **`D_vllm_c4_pc_on` 作为进入60图回归的主候选配置**，同时将 c6-on 与真实在线专家c4作为质量/资源对照。")
    A(f"5. **相对同卡原始串行的真实加速**：A 总墙钟 {f(pa_wall,1)}s。按总墙钟（含一次性vLLM服务启动）：B {f(speed('B_transformers_c4'),3)}×、C {f(speed('C_prefix_c1'),3)}×、D c2 {f(speed('D_vllm_c2_pc_on'),3)}×、D c4 off {f(speed('D_vllm_c4_pc_off'),3)}×、D c4 on **{f(speed('D_vllm_c4_pc_on'),3)}×**、D c4 real {f(speed('D_vllm_c4_pc_on_real_experts'),3)}×、D c6 on {f(speed('D_vllm_c6_pc_on'),3)}×。按服务墙钟（不计启动，用于大规模摊销参考）：D c2 {f(speed('D_vllm_c2_pc_on','wall_service_s'),3)}×、D c4 off {f(speed('D_vllm_c4_pc_off','wall_service_s'),3)}×、D c4 on **{f(speed('D_vllm_c4_pc_on','wall_service_s'),3)}×**、D c4 real {f(speed('D_vllm_c4_pc_on_real_experts','wall_service_s'),3)}×、D c6 on {f(speed('D_vllm_c6_pc_on','wall_service_s'),3)}×。")
    A("6. **200/1000图深判预计时间（基于12图实测摊销线性外推，估算非实测）**：")
    rows = []
    for name in order:
        p = groups[name]["performance"]
        per = p.get("amortized_wall_s_per_image")
        if not per:
            continue
        rows.append([group_label(name), f(per, 2), f(per * 200 / 60, 1), f(per * 1000 / 60, 1),
                     f(per * 200 / 3600, 2), f(per * 1000 / 3600, 2)])
    A(md_table(["组", "每图摊销s", "200图 分钟", "1000图 分钟", "200图 小时", "1000图 小时"], rows))
    A("")
    A("   - 口径：摊销=总墙钟/12（vLLM含一次性启动；启动在更大批量中被摊薄，故大规模更接近服务墙钟口径）。200/1000图为线性估算：未实际运行；实际还会受数据集长度分布、在线专家真实耗时占比、并发长尾、显存KV/队列影响（真实在线专家组12图摊销30.4s/图已含23次未缓存专家调用）。")
    A("7. **是否值得进入60图完整行为回归**：**值得，且应先做60图回归再考虑200/1000或正式切换**。理由：vLLM c4-on 同卡达到约3.0×总墙钟/3.6×服务墙钟吞吐，但12图已观察到并发数值路径导致的局部标签/定位差异（局部正确8/12、bbox IoU 0.4759 vs A 9/12、0.6184；跨D运行11/12样本存在行为字段变化），c6-on局部10/12与真实在线专家c4局部9/12各有取舍；这些都不足以用12图定论。建议60图固定同一12样本扩展集、同缓存口径，对比A串行与D c4-on（并可加c6-on/真实专家），重点复核标签/局部定位/证据引用（evidence_check）/bbox IoU/合成一致性，必要时对vLLM并发做重复运行量化非确定性。")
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
