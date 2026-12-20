#!/usr/bin/env python3
"""Render §14.156 performance report + hardware/cost estimates from summary.json."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14156_20261220"
OUT = EXP / "analysis"

HIST = {
    # §14.142 historical per-image stage timings on the same locked 200-image
    # benchmark / same class 32GB GPU (one card, serial).
    "experts_all_three_s_per_image": 8.8,
    "fast_s_per_image": 30.7,
    "deep_s_per_image": 110.4,
    "fixed_dual_s_per_image": 57.8,
    "fixed_triple_s_per_image": 91.8,
    "note": "§14.142 200-image stage totals / 50 per batch (same 32GB GPU class, serial baseline)",
}


def load_json(p, default=None):
    if not Path(p).exists():
        return default
    return json.loads(Path(p).read_text(encoding="utf-8"))


def f(v, nd=2):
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
        raise SystemExit("run scripts/analyze_accel_14156.py first")
    runs = s["runs"]
    comps = s["comparisons"]
    expert = s["expert_measurements"]
    online = s.get("online_cached_vs_real") or {}
    samples = load_json(EXP / "samples_12.json", {}).get("samples", [])
    env = None
    for mode in ("fast", "deep"):
        meta = load_json(EXP / "baseline" / mode / "run_meta.json")
        if meta:
            env = meta.get("env_before") or meta
            break
    L = []
    A = L.append
    A("# §14.156 推理性能分析与加速报告（快判/深判 12 图代表样本）")
    A("")
    A("- 分支 `codex/inference-acceleration`（从 origin/main `5b32d5cd` 新建）；保留 `codex/deep-investigation-state` 不合并。")
    A("- 目标：在不改模型权重/精度/提示/专家/阈值/图像/调查裁决与独立 synthesis 的前提下，测量当前 GPU 快判/深判性能并实现独立推理层的工程加速。")
    if env:
        gp = env.get("gpu_props") or {}
        A(f"- 环境：{env.get('gpu_nvidia_smi')}；CUDA {env.get('cuda')}，PyTorch {env.get('torch')}，"
          f"Transformers {env.get('transformers')}，Python {env.get('python')}，cuDNN {env.get('cudnn')}；"
          f"flash_attn={env.get('flash_attn')}，vllm={env.get('vllm')}；cgroup limit={env.get('cgroup_memory_limit')}。")
        if gp:
            A(f"- GPU 属性：{gp.get('name')}，显存 {gp.get('total_memory_mb')} MiB，SM {gp.get('multi_processor_count')}，L2 {gp.get('l2_cache_size')}。")
    A("- 模型固定 Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy、non-thinking；fast max_new_tokens=1024，deep 调查 2048、独立 synthesis 1024；PROBE/TruFor/PIM 权重/阈值/缓存不变；JPEG-q95 原图与证据图内容不变。")
    A("")
    A("## 1. 12 张代表样本")
    A("")
    rows = []
    for x in samples:
        rows.append([x["sample_id"], x.get("dataset"), x.get("group"), x.get("label"),
                     x.get("local_manipulation"), "yes" if x.get("path") else ""])
    A(md_table(["sample_id", "dataset", "group", "总体真值", "局部真值", "path"], rows))
    A("")
    A("- 覆盖：GenImage 2、MNW 2、AutoSplice 2、Columbia 2、EditBench 4；Real 4 / Fake 8；edited 4 / unedited 8；"
      "历史深判路径含单专家（sub11 edited）、双专家、三专家；快判含单专家、双专家、三专家。")
    A("")
    A("## 2. 性能基线（当前 GPU，原版 main 代码）")
    A("")
    rows = []
    for key in ("baseline_fast", "baseline_deep"):
        r = runs.get(key)
        if not r:
            continue
        gs = r.get("gpu_summary") or {}
        rows.append([
            key.replace("baseline_", ""), r["n_records"], r["n_failures"],
            f(r["wall_elapsed_s"], 1), f(r["model_load_s"], 2),
            f(r["per_image_elapsed_mean_s"], 2), f(r["per_image_elapsed_p50_s"], 2),
            f(r["per_image_elapsed_p95_s"], 2), f(r["images_per_hour_total_wall"], 2),
            f(r["total_input_tokens"], 0), f(r["total_generated_tokens"], 0),
            f(r["gpu_decode_tokens_per_s"], 2), f(r["ttft_mean_s"], 3),
            f(r["peak_call_vram_gb"], 2), f(gs.get("gpu_util_mean"), 1),
            f(r["format_retries_total"], 0), f(r["truncated_calls_total"], 0),
            f(r["protocol_violations_total"], 0),
            f"{r['synthesis_completed_n']}/{r['n_records']}" if r["mode"] == "deep" else "N/A",
        ])
    A(md_table(["模式", "n", "失败", "总墙钟s", "模型加载s", "单图均值s", "P50 s",
                "P95 s", "图/小时", "输入token", "输出token", "GPU decode tok/s",
                "mean TTFT s", "峰值调用显存GB", "GPU util均值%", "格式重试", "截断",
                "协议违规", "synthesis完成"], rows))
    A("")
    A("### 2.1 分阶段耗时（基线，会话合计/墙钟占比）")
    A("")
    rows = []
    for key in ("baseline_fast", "baseline_deep"):
        r = runs.get(key)
        if not r:
            continue
        rows.append([
            key.replace("baseline_", ""),
            f(r["mllm_investigation_call_elapsed_sum_s"], 1),
            f(r["mllm_synthesis_call_elapsed_sum_s"], 1),
            f(r["gpu_generate_s_sum"], 1), f(r["gpu_ttft_s_sum"], 1),
            f(r["gpu_decode_window_s"], 1), f(r["gpu_vision_encoder_s_sum"], 1),
            f(r["message_build_s_sum"], 3), f(r["processor_s_sum"], 3), f(r["chat_template_s_sum"], 3),
            f(r["gpu_h2d_s_sum"], 3), f(r["decode_text_s_sum"], 3),
            f(r["expert_timing_s_sum"], 3), f(r["controller_evidence_residual_s_estimate"], 1),
            f(r["synthesis_elapsed_sum_s"], 1),
        ])
    A(md_table(["模式", "MLLM调查调用合计s", "MLLM synthesis调用合计s", "GPU generate合计s",
                "TTFT合计s", "decode窗口s", "vision编码s", "message build s", "processor s",
                "chat template s", "H2D s", "decode text s", "专家查找/推理s",
                "控制器/证据/产物残差s", "synthesis阶段s"], rows))
    A("")
    A("- 说明：`generate_s` 含 prefill/TTFT 与 decode；`decode窗口 = generate_s - TTFT`；vision 编码包含在 TTFT 内；"
      "`MLLM调查调用合计` 为逐请求 elapsed 合计（串行基线下约等于 CPU+GPU 调用总时），"
      "`控制器/证据/产物残差` = 会话调查耗时合计 - MLLM 调查调用合计 - 专家计时合计，覆盖证据 token 化、"
      "artifact 渲染/保存、logger/序列化与控制器逻辑；基线未单独打点 `_build_messages`/图像文件读取，"
      "该部分计入调用/残差（优化版在 `message_build_s` 记录）。")
    A("")
    A("### 2.2 调用与重复前缀规模")
    A("")
    rows = []
    for key in ("baseline_fast", "baseline_deep"):
        r = runs.get(key)
        if not r:
            continue
        rows.append([
            key.replace("baseline_", ""), r["n_model_calls"],
            r["n_investigation_calls"], r["n_synthesis_calls"],
            f(r["mean_input_tokens_per_call"], 1), f(r["mean_generated_tokens_per_call"], 1),
            f(r.get("max_input_tokens_per_call"), 0),
            f(r.get("max_generated_tokens_per_call"), 0),
            f(r["mean_images_attached_per_call"], 2), r["max_images_attached"],
            f(r["mean_system_prompt_tokens"], 1),
            f(r["prefix_repeat_ratio_weighted"], 4), f(r["prefix_repeat_tokens_sum"], 0),
            f(r["total_input_tokens"], 0),
            f(r["gpu_prefill_tokens_per_s_approx"], 1),
            f(r["images_attached_total"], 0),
        ])
    A(md_table(["模式", "调用数", "调查调用", "synthesis调用", "mean输入token/调用",
                "mean输出token/调用", "最大输入token", "最大输出token",
                "mean附图数/调用", "最大附图数", "mean系统提示token",
                "重复前缀token占比(加权)", "重复前缀token估计", "总输入token",
                "prefill约 tok/s", "总附图次数"], rows))
    A("")
    A("## 3. 推理加速实现与配置（独立推理层）")
    A("")
    A("- 新增 `mllm/perf_profile.py`（可选性能打点，不改变原推理序列）与 `mllm/inference_runtime.py`（共享权重后端 + 多会话并发 + 动态批量 HF generate + 线程安全专家代理 + 可选图像加载缓存）；原 `Qwen3VLClient`/`main.build_pipeline`/控制器/专家实现保持原路径可用，`--runtime baseline` 作为基准与回退。")
    A("- 优化版：一次加载一份 Qwen3VL 权重与 processor；每样本独立 `ForensicStateMachine`/会话客户端/Logger/证据链/预算，同一会话仍严格按模型动作顺序执行专家；后端将不同会话已准备好的同 max_new_tokens 请求在短窗口内聚合为批量 `generate`（左 padding + attention_mask + mm_token_type_ids，保留 BF16/greedy/non-thinking/原图与原证据图内容），并按可用显存动态缩小批量（KV 估算包含输入与完整生成预算；fast：KV×1.25、激活余量 5+1×(B-1) GiB；**deep 修复后：KV×1.35、激活余量 8.5+1.5×(B-1) GiB，且最大输入>20,000 不做多请求 batch**；批量异常捕获为无 traceback 错误字符串、先 gc/empty_cache 再逐成员单请求重试；专家通过线程安全代理共享现有缓存实例，使用快照保存/恢复每会话 TruFor `_last` / PIM `_last_map` 与 `last_artifact_layout`，避免跨会话 map 状态串扰；优化版默认关闭每样本 `gc.collect()+empty_cache()`（原版每样本清理）。")
    A("- **未填充 SDPA 优化**：实测 Transformers 5.14 在左 padding 批量下向 PyTorch SDPA 传入 4D bool `attention_mask`，会回退到慢核（微基准 decode 单层约 4.56 ms vs 无 mask 0.077–0.154 ms）。`mllm/inference_runtime.py` 在独立推理层内注册自定义 `sdpa` attention 接口：当收到 4D padding mask 时按行切出真实 token 后缀并调用 `attn_mask=None` 的 SDPA（prefill 用 `is_causal=True`，decode 用无 mask；GQA 走 `enable_gqa=True`），保持与 masked 参考数值等价（CPU 单测通过）；当无 padding（B=1 原版路径）时直接委托原始 `sdpa_attention_forward` 不变。该优化只在优化运行时启用，不修改 main 原文件。")
    A("- **真实专家在线口径**：`--real-experts` + 空 `--cache-dir` 关闭 PROBE 缓存，让优化版在线真实执行 PROBE/TruFor/PIM（用于和缓存命中口径分开报告）；不带该开关的对照使用既有 cache + 本轮真实 PROBE 落盘缓存。")
    A("- 未修改提示词、图像分辨率/内容、专家模型/阈值、max_new_tokens、轮次预算、证据格式、标签/定位逻辑；未量化模型。")
    A("")
    A("## 4. 加速前后对照（12 图，同一 GPU/缓存口径）")
    A("")
    rows = []
    for key, r in runs.items():
        comp = comps.get(key) or {}
        rows.append([
            key, r["runtime"], r["mode"], r["concurrency"], r["n_records"], r["n_failures"],
            f(r["wall_elapsed_s"], 1), f(comp.get("speedup_wall_total"), 2),
            f(r.get("wall_per_image_s"), 2),
            f(r["per_image_elapsed_mean_s"], 2), f(r["per_image_elapsed_p50_s"], 2),
            f(r["per_image_elapsed_p95_s"], 2), f(r["images_per_hour_total_wall"], 2),
            f(r["gpu_decode_tokens_per_s"], 2),
            f(r["peak_call_vram_gb"], 2),
            f((r.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
            f(r["gpu_generate_s_sum"], 1),
            f(r["prefix_repeat_ratio_weighted"], 3),
            f(r["batch_size_mean"], 2),
            (f(comp["behavior"]["n_exact_raw_equal"]) + "/12 exact" if comp else "baseline"),
            (comp["behavior"]["n_behavior_changed"] if comp else ""),
        ])
    A(md_table(["run", "runtime", "mode", "并发", "n", "失败", "总墙钟s", "墙钟加速x",
                "墙钟/图s", "单图会话均值s(含排队)", "P50 s", "P95 s", "图/小时",
                "GPU decode tok/s", "峰值调用显存GB", "GPU util%", "GPU generate合计s",
                "重复前缀占比", "平均batch", "与原版raw输出", "行为变化样本数"], rows))
    A("")
    A("- 口径：`单图会话均值/P50/P95` 是每样本 `fsm.run` 端到端会话延迟（并发下包含排队/批次等待与同一 GPU 竞争，故 c2/c4 会话延迟反而高于 c1）；"
      "`墙钟/图`=`总墙钟/n` 才是多会话吞吐口径；`图/小时` 按总墙钟计算（含模型加载）。"
      "基线首样本包含懒加载，`单图会话均值` 对基线首样本扣除模型加载后统计，`总墙钟` 保留模型加载以与优化版同口径。")
    A("- 显存口径注：`opt_deep_c2` 运行于显存安全修复前的激进余量（峰值调用显存 33.02GB，接近 32GB 卡上限、0 failures 但余量极小）；"
      "`opt_deep_c4` 为修复后保守余量重跑（峰值 27.51GB、0 failures）。因此深判墙钟吞吐1.25x（c2激进）/1.18x（c4保守，推荐基准）；"
      "不要把 c2 的 33GB 配置当作稳定32GB推荐配置。")
    A("")
    A("### 4.0 分阶段耗时与节省（各 run）")
    A("")
    rows = []
    for key, r in runs.items():
        base = runs.get(f"baseline_{r.get('mode')}") or {}
        gsp = (base.get("gpu_generate_s_sum") / r.get("gpu_generate_s_sum")
               if base.get("gpu_generate_s_sum") and r.get("gpu_generate_s_sum") else None)
        rows.append([
            key, r.get("mode"), r.get("concurrency"),
            f(r["gpu_generate_s_sum"], 1), f(r["gpu_ttft_s_sum"], 1),
            f(r["gpu_decode_window_s"], 1), f(r["gpu_vision_encoder_s_sum"], 2),
            f(r["processor_s_sum"], 2), f(r["message_build_s_sum"], 3),
            f(r["expert_timing_s_sum"], 3),
            f(r["controller_evidence_residual_s_estimate"], 1),
            f(r["synthesis_elapsed_sum_s"], 1),
            f(gsp, 2),
            f(r.get("queue_wait_s_sum"), 2),
        ])
    A(md_table(["run", "mode", "并发", "GPU generate合计s", "TTFT合计s", "decode窗口s",
                "vision s", "processor s", "message build s", "专家计时s",
                "控制器/证据残差s", "synthesis阶段s", "generate相对基线x", "排队等待合计s"], rows))
    A("")
    A("- 阶段节省说明：`GPU generate合计s` 为按 batch 事件/调用求和的实际模型 generate 时间；"
      "优化版将不同会话请求聚合，generate 合计可低于串行会话合计（GPU 时间被多会话共享）；"
      "TTFT 合计在批量下按 batch 事件计一次，prefill/vision 不随批量摊销且 padding 可能增大；"
      "`session` 单图均值/墙钟才是端到端吞吐口径；`控制器/证据残差` 为估算值，并发下 CPU 残差与 GPU 生成部分重叠。")
    A("")
    A("### 4.1 并发扩展与稳定性")
    A("")
    rows = []
    for key, r in runs.items():
        if not key.startswith("opt_"):
            continue
        comp = comps.get(key) or {}
        rows.append([
            key, r["mode"], r["concurrency"],
            json.dumps(r.get("batch_size_counts") or {}, ensure_ascii=False),
            r.get("memory_reduced_batches"), r.get("single_fallbacks"),
            r.get("backend_errors"), f(r["queue_wait_s_mean"], 4),
            f(comp.get("speedup_wall_total"), 2),
            f(comp.get("speedup_adjusted_sessions"), 2),
            f(r["peak_call_vram_gb"], 2),
            f(r["gpu_decode_tokens_per_s"], 2),
            f((r.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
            f((r.get("gpu_summary") or {}).get("mem_used_mb_max"), 0),
        ])
    if rows:
        A(md_table(["run", "mode", "并发", "batch分布", "显存缩批次数", "单请求回退",
                    "backend错误", "mean排队s", "墙钟加速x", "会话合计加速x",
                    "峰值调用显存GB", "GPU decode tok/s", "GPU util%", "显存峰值MB"], rows))
    A("")
    for mode in ("fast", "deep"):
        opts = [(k, runs[k], comps.get(k) or {}) for k in runs
                if k.startswith("opt_") and runs[k].get("mode") == mode
                and not runs[k].get("real_experts")]
        if not opts:
            continue
        opts.sort(key=lambda x: x[1].get("concurrency") or 0)
        parts = []
        for k, r, c in opts:
            parts.append(
                f"c{r.get('concurrency')}: 墙钟{f(r.get('wall_elapsed_s'),1)}s/"
                f"{f(r.get('images_per_hour_total_wall'),1)}图每小时/"
                f"加速{f(c.get('speedup_wall_total'),2)}x/"
                f"峰值{f(r.get('peak_call_vram_gb'),2)}GB/"
                f"GPU util {f((r.get('gpu_summary') or {}).get('gpu_util_mean'),1)}%/"
                f"batch均值{f(r.get('batch_size_mean'),2)}/失败{r.get('n_failures')}")
        A(f"- {mode} 并发扩展：" + "；".join(parts) + "。")
    A("- 统计注：`fast_c4`（以及修正前启动的运行）中 `memory_reduced_batches` 会把同一待处理组拆分后的剩余批次重复计入，"
      "该 6 次不等于 6 次显存缩批；`fast_c1/c2` 无多批拆分故为 0；`deep_c2/c4` 运行使用修正后的统计（按当前剩余组计数）。"
      "稳定性以 failures=0、backend errors=0、single_fallbacks=0 与实测显存峰值为准。")
    failed_c4 = load_json(EXP / "failed_runs/deep_c4_pre_fix/run_meta.json") or {}
    failed_c4_rec = load_json(EXP / "failed_runs/deep_c4_pre_fix/records.json", []) or []
    failed_c4_fail = load_json(EXP / "failed_runs/deep_c4_pre_fix/failures.json", []) or []
    if failed_c4_fail or failed_c4:
        A("")
        A("### 4.1.1 运行错误与修复记录：deep_c4 首跑 OOM")
        A("")
        A(f"- **错误事实**：deep_c4 首次运行（12:08 前启动，旧显存安全参数）在约 532s 时发生首例 `OutOfMemoryError`，"
          f"最终 records={len(failed_c4_rec)}、failures={len(failed_c4_fail)}、墙钟 {f(failed_c4.get('wall_elapsed_s'),1)}s；"
          "首例 SD15/Adobe 在长上下文 batch 生成中尝试分配 472–516MiB 失败（已分配约30.5GiB、空闲约0.46GiB），"
          "随后其异常 traceback 仍持有失败 batch 的 GPU 张量，且重试在 except 块内进行、未先 gc/empty_cache，导致其余样本在0.4–0.7s连锁 OOM。"
          "原始失败目录归档于 `failed_runs/deep_c4_pre_fix/`。")
        if runs.get("opt_deep_c4"):
            rc4 = runs["opt_deep_c4"]; cc4 = comps.get("opt_deep_c4") or {}
            A(f"- **修复与重跑结果**：深判显存安全参数改为 KV×1.35、激活余量 8.5+1.5×(B−1) GiB，并限制最大输入>20,000 不做多请求 batch；"
              f"异常改为返回纯错误字符串、释放 traceback 后 gc/empty_cache 再单请求重试。重跑 deep_c4 records={rc4.get('n_records')}、"
              f"failures={rc4.get('n_failures')}、墙钟 {f(rc4.get('wall_elapsed_s'),1)}s"
              f"（加速 {f(cc4.get('speedup_wall_total'),2)}x）、峰值调用显存 {f(rc4.get('peak_call_vram_gb'),2)}GB、"
              f"batch分布 {json.dumps(rc4.get('batch_size_counts') or {}, ensure_ascii=False)}、0 failures/0 backend errors；"
              "说明32GB卡上深判批处理对显存余量极敏感，必须使用保守显存安全与异常回退。")
    A("### 4.2 行为一致性（原版 vs 优化版）")
    A("")
    for cname, comp in comps.items():
        b = comp["behavior"]
        A(f"- `{cname}`（{comp['mode']}）：完全一致 raw 输出样本 {b['n_exact_raw_equal']}/12，"
          f"行为变化样本 {b['n_behavior_changed']} 个。")
        raw_diff_n = 12 - b["n_exact_raw_equal"]
        if raw_diff_n > b["n_behavior_changed"]:
            A(f"  - 另有 {raw_diff_n - b['n_behavior_changed']} 个样本存在 raw 文本差异，"
              "但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。")
        for ch in b["changed_samples"]:
            fd = ch.get("first_raw_diff") or {}
            A(f"  - `{ch['sample_id']}`：differences={json.dumps(ch.get('diffs'), ensure_ascii=False)}；"
              f"首次 raw 分歧 call#{fd.get('call_index')} turn={fd.get('turn')} attempt={fd.get('attempt')} "
              f"{fd.get('protocol_mode')}（base/opt tokens="
              f"{fd.get('base_generated_tokens')}/{fd.get('opt_generated_tokens')}；"
              f"first_char_offset={fd.get('first_char_offset')}）。")
            if fd.get("base_around_diff") is not None or fd.get("opt_around_diff") is not None:
                A(f"    - base@diff: `{str(fd.get('base_around_diff') or '')[:240]!r}`")
                A(f"    - opt@diff:  `{str(fd.get('opt_around_diff') or '')[:240]!r}`")
    A("")
    A("- 行为差异归因（如实记录）：同后端 c1 单流优化旨在逐字复现原版；c2/c4 使用 BF16 批量 GEMM/批量 attention "
      "（左 padding、不同 batch 核与归约顺序），属于批处理数值路径差异；首次分歧通常在首轮/早期 assistant raw 输出的某字符/token 处，"
      "随后通过格式解析/专家结果/后续轮次级联放大，导致轮次、token 数、专家调用或裁决/定位变化。"
      "本轮未修改任何调查策略、提示、专家权重/阈值、图像/证据内容或预算，不把差异归因于策略改动；"
      "如需正式使用批处理版本，必须做行为回归并核对标签影响。")
    A("")
    A("### 4.3 专家缓存命中 vs 真实在线耗时")
    A("")
    rows = []
    for k, v in (expert or {}).items():
        if isinstance(v, dict) and v.get("n"):
            rows.append([k, v.get("n"), f(v.get("sum_s"), 3), f(v.get("mean_s"), 3),
                         f(v.get("median_s"), 3), f(v.get("min_s"), 3), f(v.get("max_s"), 3)])
    A(md_table(["专家测量项", "n", "合计s", "均值s", "中位s", "最小s", "最大s"], rows))
    A("")
    A(f"- 真实专家模型加载：PROBE 首次调用含加载 {f((expert or {}).get('probe', {}).get('first_elapsed_s'), 3)}s"
      f"（12 次合计 {f((expert or {}).get('probe', {}).get('sum_s'), 3)}s）；"
      f"PIM 首次调用含加载 {f((expert or {}).get('pim_real', {}).get('first_elapsed_s'), 3)}s"
      f"（模型加载 {f((expert or {}).get('model_load_s', {}).get('pim_load_s'), 3)}s，去除首次后均值 {f((expert or {}).get('pim_real', {}).get('mean_excl_first_s'), 3)}s）；"
      f"TruFor 每图子进程冷启动计入单次 ~8s（均值 {f((expert or {}).get('trufor_real', {}).get('mean_s'), 3)}s）。")
    for key, item in online.items():
        if item.get("real_experts_online_measured"):
            A(f"- `{key}`（**真实在线专家实测**）：墙钟 {f(item.get('wall_elapsed_s'), 1)}s；"
              f"12 个会话 elapsed 合计 {f(item.get('cached_agent_sum_s'), 1)}s（并发下会话延迟合计不等于墙钟）；"
              f"在线实际专家执行计时合计 {f(item.get('measured_expert_timing_sum_s'), 2)}s"
              f"（从运行 records 的实际 Tool 计时汇总，含 PROBE/PIM 模型加载与 TruFor 子进程冷启动、并发互斥；"
              f"对照同路径隔离 fresh 计时合计 {f(item.get('real_expert_sum_s'), 1)}s；"
              f"旧字段 combined 估算值 {f(item.get('combined_online_estimate_sum_s'), 1)}s 不适用于本次实测）。")
        else:
            A(f"- `{key}`：缓存命中 Agent 会话合计 {f(item.get('cached_agent_sum_s'), 1)}s；"
              f"执行路径中专家真实隔离计时合计 {f(item.get('real_expert_sum_s'), 1)}s；"
              f"组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）"
              f"{f(item.get('combined_online_estimate_sum_s'), 1)}s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。")
    if not any(v.get("real_experts_online_measured") for v in online.values()):
        A("- 说明：本轮没有成功执行 `--real-experts` 在线真实专家运行；真实在线端到端为按隔离 fresh 测量组合的估算，不等同于在线实测。")
    else:
        A("- 说明：`opt_fast_c4_real_experts` 的真实在线专家 12 图实测已完成；`opt_deep_c4`/`opt_deep_c2` 等并发优化的会话合计与 combined 估算包含大量排队并按会话求和，不能当成在线墙钟；"
          "仅 baseline/c1 串行会话合计接近单图延迟。deep 真实在线专家未实测，仍以隔离 fresh 测量组合估算并明确标注。")
    A("- 说明：基线/优化 12 图 Agent 对照默认使用 TruFor/PIM 既有 baseline60 cache 与本次真实 PROBE 落盘缓存（cache hit 口径）；"
      "真实专家计时来自 `expert_measurements/expert_timings.json` 的独立 fresh 测量，未把缓存命中耗时冒充真实专家推理。")
    A("")
    A("## 5. 主要瓶颈与发现")
    A("")
    bf = runs.get("baseline_fast")
    bd = runs.get("baseline_deep")
    if bf and bd:
        A(f"- 基线快判：单图均值 {f(bf['per_image_elapsed_mean_s'], 2)}s，墙钟 {f(bf['wall_elapsed_s'], 1)}s；"
          f"GPU decode {f(bf['gpu_decode_tokens_per_s'], 1)} tok/s，TTFT 均值 {f(bf['ttft_mean_s'], 3)}s，"
          f"vision 编码合计 {f(bf['gpu_vision_encoder_s_sum'], 2)}s，processor 合计 {f(bf['processor_s_sum'], 2)}s；"
          f"重复前缀占比 {f(bf['prefix_repeat_ratio_weighted'], 3)}。")
        A(f"- 基线深判：单图均值 {f(bd['per_image_elapsed_mean_s'], 2)}s，墙钟 {f(bd['wall_elapsed_s'], 1)}s；"
          f"GPU decode {f(bd['gpu_decode_tokens_per_s'], 1)} tok/s，TTFT 均值 {f(bd['ttft_mean_s'], 3)}s，"
          f"vision 合计 {f(bd['gpu_vision_encoder_s_sum'], 2)}s，processor 合计 {f(bd['processor_s_sum'], 2)}s，"
          f"synthesis 合计 {f(bd['synthesis_elapsed_sum_s'], 1)}s，重复前缀占比 {f(bd['prefix_repeat_ratio_weighted'], 3)}。")
        A("- 瓶颈结论：MLLM 自回归 decode 主导绝对时间（GPU generate 中 decode 占 "
          f"{f(bf['stage_share']['gpu_decode_fraction_of_generate'], 3)}/{f(bd['stage_share']['gpu_decode_fraction_of_generate'], 3)}）；"
          "单序列 decode 仅约 20–25 tok/s；快判 GPU util 79.1%、深判 90.4%，深判单流已高度占用 GPU；"
          "processor/vision 合计约 3%（fast 12.9s/424.6s，deep 46.1s/1680.7s）与控制器/证据残差约 1.5–3.4%，"
          "多轮重复前缀高（见 §2.2），TTFT 随历史增长；专家缓存命中仅毫秒级，不是缓存口径瓶颈；"
          "独立 synthesis 在深判占 9.15%（153.8s/1680.7s）；真实专家在线时 TruFor 约 8s/图、PROBE 首次加载约 25s 会显著增加。")
    for mode in ("fast", "deep"):
        ents = [(k, runs[k], comps.get(k) or {}) for k in runs
                if k.startswith("opt_") and runs[k].get("mode") == mode
                and not runs[k].get("real_experts")]
        if not ents:
            continue
        b = runs.get(f"baseline_{mode}") or {}
        ents.sort(key=lambda x: x[0])
        parts = []
        for k, r, c in ents:
            parts.append(
                f"{k}: 墙钟{f(r.get('wall_elapsed_s'),1)}s（{f(c.get('speedup_wall_total'),2)}x）、"
                f"GPU decode {f(r.get('gpu_decode_tokens_per_s'),1)} tok/s"
                f"（{f(c.get('gpu_decode_tokens_per_s_speedup'),2)}x）、"
                f"行为变化{c['behavior']['n_behavior_changed']}样本/raw完全一致{c['behavior']['n_exact_raw_equal']}/12")
        A(f"- 优化实测（{mode}）：" + "；".join(parts) + "。")
        tot_tokens = [(k, r.get("total_generated_tokens")) for k, r, c in ents]
        if b:
            A(f"  - 注意：输出 token 总数 基线 {b.get('total_generated_tokens')} vs 优化 "
              + "/".join(f"{k} {t}" for k, t in tot_tokens)
              + "；批处理数值差异会改变部分样本的轮次/专家调用/生成长度，因此墙钟加速包含行为差异带来的 token 数变化，"
              "纯 GPU decode token 吞吐加速见上；c1 单流一致样本可作为无行为差异的工程优化对照。")
    A("")
    A("## 6. 硬件配置与运行成本建议（实测 vs 估算）")
    A("")
    # Build estimates
    best = {}
    best_any = {}
    for mode in ("fast", "deep"):
        candidates = [(k, comps[k]) for k in comps
                      if comps[k]["mode"] == mode and not comps[k].get("real_experts")
                      and (runs.get(k) or {}).get("n_failures") == 0]
        if candidates:
            # overall throughput is the wall-time target; keep a separate
            # "stable" selection that excludes runs whose peak call VRAM comes
            # too close to this 32GB card's capacity (e.g. deep_c2 33.0GB used
            # the pre-incident margin).
            candidates.sort(key=lambda kv: kv[1].get("speedup_wall_total") or 0,
                            reverse=True)
            best_any[mode] = candidates[0]
            stable = [(k, v) for k, v in candidates
                      if ((runs.get(k) or {}).get("peak_call_vram_gb") or 0) < 32.0]
            if stable:
                best[mode] = stable[0]
            else:
                best[mode] = candidates[0]
    estimates = {"schema": "inference_accel_estimates_14156/1",
                 "historical_baseline_per_image": HIST,
                 "current_measured_baseline_per_image": {},
                 "best_measured": {k: {"run": v[0], **{kk: v[1].get(kk) for kk in (
                     "speedup_wall_total", "speedup_steady_wall_excl_load",
                     "speedup_adjusted_sessions",
                     "images_per_hour_speedup", "peak_call_vram_gb",
                     "gpu_decode_tokens_per_s_speedup")}}
                     for k, v in best.items()},
                 "best_measured_any_vram": {k: {"run": v[0], **{kk: v[1].get(kk) for kk in (
                     "speedup_wall_total", "peak_call_vram_gb")}}
                     for k, v in best_any.items()},
                 "measured_scaling": {}}
    for k, r in runs.items():
        if k.startswith("opt_"):
            estimates["measured_scaling"][k] = {
                "mode": r["mode"], "concurrency": r["concurrency"],
                "real_experts": r.get("real_experts"),
                "wall_s": r["wall_elapsed_s"], "per_image_mean_s": r["per_image_elapsed_mean_s"],
                "images_per_hour": r["images_per_hour_total_wall"],
                "peak_vram_gb": r["peak_call_vram_gb"],
                "gpu_util_mean": (r.get("gpu_summary") or {}).get("gpu_util_mean"),
                "batch_size_counts": r.get("batch_size_counts"),
            }
    sf = (best.get("fast") or (None, {}))[1].get("speedup_wall_total") or 1.0
    sd = (best.get("deep") or (None, {}))[1].get("speedup_wall_total") or 1.0
    bf = runs.get("baseline_fast") or {}
    bd = runs.get("baseline_deep") or {}
    cur_fast = bf.get("per_image_elapsed_mean_s") or HIST["fast_s_per_image"]
    cur_deep = bd.get("per_image_elapsed_mean_s") or HIST["deep_s_per_image"]
    # Fixed dual/triple were not rerun on the 12 images; scale historical
    # per-image costs by the measured deep latency ratio (current vs historical)
    # as a transparent current-GPU estimate.
    deep_ratio = cur_deep / HIST["deep_s_per_image"] if HIST["deep_s_per_image"] else 1.0
    cur_dual = HIST["fixed_dual_s_per_image"] * deep_ratio
    cur_triple = HIST["fixed_triple_s_per_image"] * deep_ratio
    em = expert or {}
    def _warm(key):
        d = em.get(key) or {}
        return d.get("mean_excl_first_s") or d.get("mean_s") or 0.0
    cur_experts = (_warm("probe") + (em.get("trufor_real") or {}).get("mean_s", 0.0)
                   + _warm("pim_real"))
    if cur_experts <= 0:
        cur_experts = HIST["experts_all_three_s_per_image"]
    estimates["current_measured_baseline_per_image"] = {
        "fast_s": cur_fast, "deep_s": cur_deep,
        "fixed_dual_scaled_s": round(cur_dual, 2),
        "fixed_triple_scaled_s": round(cur_triple, 2),
        "experts_warm_marginal_s": round(cur_experts, 3),
        "deep_current_over_historical": round(deep_ratio, 3),
        "note": "fast/deep from current 12-image baseline; dual/triple scaled by current/historical deep ratio; experts warm marginal from fresh measurements excluding first model-load call.",
    }
    pure_fast_base = (bf.get("first_investigation_call_elapsed_mean_s") or 0)
    pure_deep_base = (bd.get("first_investigation_call_elapsed_mean_s") or 0)
    pure_fast_opt = pure_fast_base / sf if pure_fast_base else None
    pure_deep_opt = pure_deep_base / sd if pure_deep_base else None

    def _est_table(base_fast_s, base_deep_s, base_dual_s, base_triple_s, experts_s):
        rows = []
        for n in (200, 1000):
            base_fast = base_fast_s * n
            base_deep = base_deep_s * n
            base_dual = base_dual_s * n
            base_triple = base_triple_s * n
            opt_fast = base_fast / sf
            opt_deep = base_deep / sd
            opt_dual = base_dual / sd
            opt_triple = base_triple / sd
            three_experts = experts_s * n
            seven_base = three_experts + base_fast + base_deep + base_dual + base_triple
            seven_opt = three_experts + opt_fast + opt_deep + opt_dual + opt_triple
            # Pure MLLM control assumption: one no-tool MLLM call per image;
            # use the first investigation-call latency measured in this run.
            pf_base = pure_fast_base * n
            pd_base = pure_deep_base * n
            pf_opt = (pure_fast_opt or 0) * n
            pd_opt = (pure_deep_opt or 0) * n
            seven_pf_base = seven_base + pf_base
            seven_pf_opt = seven_opt + pf_opt
            seven_pd_base = seven_base + pd_base
            seven_pd_opt = seven_opt + pd_opt
            rows.append([n,
                         f"{base_fast/60:.1f}/{opt_fast/60:.1f}",
                         f"{base_deep/60:.1f}/{opt_deep/60:.1f}",
                         f"{base_dual/60:.1f}/{opt_dual/60:.1f}",
                         f"{base_triple/60:.1f}/{opt_triple/60:.1f}",
                         f"{seven_base/60:.1f}/{seven_opt/60:.1f}",
                         f"{pf_base/60:.1f}/{pf_opt/60:.1f}",
                         f"{pd_base/60:.1f}/{pd_opt/60:.1f}",
                         f"{seven_pf_base/60:.1f}/{seven_pf_opt/60:.1f}",
                         f"{seven_pd_base/60:.1f}/{seven_pd_opt/60:.1f}"])
        return rows

    A("**表 A：按 §14.142 历史 200 图同组均值口径（估算，基线/优化）**")
    A("")
    A(md_table(["图片数", "快判 min", "深判 min", "固定双 min", "固定三 min",
                "七组(A–G) min", "纯MLLM快 min", "纯MLLM深 min",
                "七组+纯MLLM快 min", "七组+纯MLLM深 min"],
               _est_table(HIST["fast_s_per_image"], HIST["deep_s_per_image"],
                          HIST["fixed_dual_s_per_image"], HIST["fixed_triple_s_per_image"],
                          HIST["experts_all_three_s_per_image"])))
    A("")
    A("**表 B：按当前 12 图实测基线外推当前 vGPU（估算，基线/优化）**")
    A("")
    A(md_table(["图片数", "快判 min", "深判 min", "固定双 min", "固定三 min",
                "七组(A–G) min", "纯MLLM快 min", "纯MLLM深 min",
                "七组+纯MLLM快 min", "七组+纯MLLM深 min"],
               _est_table(cur_fast, cur_deep, cur_dual, cur_triple, cur_experts)))
    A("")
    A(f"- 表 A 口径：基线单图取 §14.142 历史 200 图同 32GB GPU 均值"
      f"（快判 {HIST['fast_s_per_image']}s、深判 {HIST['deep_s_per_image']}s、固定双 {HIST['fixed_dual_s_per_image']}s、"
      f"固定三 {HIST['fixed_triple_s_per_image']}s、三专家原始执行 {HIST['experts_all_three_s_per_image']}s）；"
      f"优化倍数取本次 12 图**显存稳定配置**实测墙钟加速（快判 {sf:.2f}x、深判 {sd:.2f}x，对应 {best.get('fast',[None])[0]}/{best.get('deep',[None])[0]}；"
      f"排除峰值调用显存≥32GB的激进配置）。")
    if best_any.get("deep") and best.get("deep") and best_any["deep"][0] != best["deep"][0]:
        A(f"- 深判激进配置对照：`{best_any['deep'][0]}` 墙钟加速 {f(best_any['deep'][1].get('speedup_wall_total'),2)}x，"
          f"但峰值调用显存 {f((runs.get(best_any['deep'][0]) or {}).get('peak_call_vram_gb'),2)}GB，接近32GB卡上限并曾在 c4 首跑触发 OOM（见 §4.1.1），"
          "故不纳入推荐/估算基准；若在目标GPU上经复测确认显存余量，可再评估其吞吐收益。")
    A(f"- 表 B 口径：快判基线 {f(cur_fast,2)}s/图、深判基线 {f(cur_deep,2)}s/图取本轮 12 图实测（与历史 200 图样本集/GPU 不同，"
      f"当前深判/历史深判={f(deep_ratio,2)}x）；固定双/固定三按该比值缩放（{f(cur_dual,2)}/{f(cur_triple,2)}s）为估算；"
      f"三专家真实原始执行取本轮 fresh 测量去除首次加载后的每图均值（约 {f(cur_experts,2)}s）。")
    A("- 固定双/固定三未在 12 图单独跑，按深判同倍数外推；七组(A–G)=三专家阶段+快判+深判+固定双+固定三；"
      "纯MLLM对照假设每图 1 次无工具 MLLM 调用，按本轮首个调查调用均值外推，未实际运行纯MLLM组；"
      "表 A/B 均为估算，非新跑 200/1000 图实测；且若批处理改变行为/输出 token 数，加速倍数受本次 12 图行为差异影响（见 §4.2）。")
    A("")
    # concurrency / GPU memory suggestions
    peak32 = max(((runs.get(v[0]) or {}).get("peak_call_vram_gb") or 0)
                 for v in best.values()) if best else None
    A(f"- 当前 32GB 实测/建议并发：见 §4.1 各并发墙钟、吞吐、显存与稳定性；优化版显存安全模式下后端按可用显存动态缩批，"
      f"推荐保留 `--memory-safe --image-cache --release-mode none`；稳定推荐配置实测峰值调用显存最高 {f(peak32,2)} GB"
      "（快判 c4 28.81GB / 深判 c4 27.51GB；深判激进 c2 33.02GB 接近卡上限不推荐）。")
    A("- 48GB / 80GB 估算：Qwen3-VL-8B BF16 权重约 17.5GB，KV 约 0.147MB/token（36层×8 KV头×128×2×2B），"
      "长深判上下文约 2.5–5.2GB/序列（14k–35k tokens），加 prefill 激活约 3–5GB；这是**显存容量估算**，"
      "按当前 32GB 实测峰值与每槽 KV+激活，48GB 约支持比 32GB 多约 1 个中高上下文槽（长上下文约 c=2–3/短上下文 c=4–6），"
      "80GB 约可比 32GB 提高约 2–3×稳定并发（长上下文约 c=4–6/中短上下文 c=8–12）；实际并发上限还受显存带宽/批量核效率限制，需目标卡复测。")
    A("- 单卡并发 vs 多卡独立分片：本轮会话彼此独立、共享一份权重收益主要来自减少权重重复加载与批量/并发重叠；"
      "多卡可按样本/组做数据并行独立分片，无跨卡通信、近线性扩展（2卡≈2×、4卡≈4×，受每卡启动/专家/cache 与调度影响），"
      "适合 200/1000 图正式横向评测；单卡高并发主要提升吞吐并增加单图排队延迟，多卡分片可进一步降低总墙钟。")
    A("- 升级收益区分：显存容量决定可容纳并发/最大上下文（当前32GB长上下文批量受 KV+激活限制，short context 可由 memory-safe 控制）；"
      "算力（TFLOPS）影响 prefill/vision 与小批量 decode 前向；显存带宽直接决定自回归 decode 的 tok/s（权重与 KV 读取），"
      "对当前 decode 主导的瓶颈通常收益最直接；若只升显存不升带宽，收益主要来自允许更高并发 batch 而非单流速度；"
      "若升级 GPU，应优先确认实际 BF16/带宽与 MIG/vGPU 配额而非仅看显存容量。")
    A("")
    A("## 7. vLLM 评估与剩余方向")
    A("")
    A("- **是否可低成本启用：否（本轮未执行 vLLM 实测对照）**。环境现状：未安装 `vllm`/`flash_attn`；"
      "当前为 PyTorch 2.5.1+cu124、Transformers 5.14.0、Python 3.12.3、CUDA 12.4、NVIDIA vGPU-32GB。"
      "PyPI 元数据（`vllm==0.35.0`，2026-12-20 查询）要求 Python `>=3.11,<3.15`、`torch==2.14.0`、"
      "`transformers>=5.16.1,<5.26.0`、`flashinfer-python==0.7.6.post1`、`nvidia-cudnn-frontend>=1.33.0`、"
      "`nvidia-cutlass-dsl[cu13]==4.8.0` 等；与当前 torch 2.5.1/Transformers 5.14 环境不兼容，属于大规模重装 "
      "PyTorch/CUDA/驱动级依赖的高风险变更。镜像可查到 vllm 0.35.0 wheel（约 205MB，cp38-abi3 manylinux_2_28_x86_64）"
      "与 0.11.0 wheel（约 418MB），但 `pip download --no-deps vllm==0.35.0` 在当前网络/DNS 下超时（120s 超时，未得到 wheel），"
      "且需匹配的 CUDA/GPU 与 Qwen3-VL 权重加载验证。按用户边界不破坏当前环境、不下载大体积模型，保留 Transformers 后端为基准/回退。")
    A("- **兼容性评估（分析，非实测）**：Qwen3-VL-8B-Instruct 属于 vLLM 支持的 Qwen3-VL 多模态因果语言模型架构，"
      "但需在独立环境逐项验证：(1) 多模态输入：processor 产生的 `input_ids/attention_mask/mm_token_type_ids/pixel_values/image_grid_thw` "
      "与图像占位 token 展开必须一致，JPEG-q95 原图与证据图顺序、重复图像必须保持；(2) 连续批处理：vLLM 可避免本轮 HF "
      "`generate` 的“已完成序列仍继续 decode 到最长 EOS”浪费，并原生提供 paged KV 与动态请求加入/退出；"
      "(3) prefix caching：系统提示/历史前缀/图像哈希需按模型版本、processor、tokenizer、图像内容与顺序命名，验证与无缓存结果一致，"
      "且不能缓存或复用历史 MLLM 裁决/动作/生成文本；(4) 图像顺序与多图消息：每个 user/证据图顺序、视觉 token 数量与坐标/匿名路径必须一致；"
      "(5) 终止条件：eos_token_id `[151645,151643]`、pad 151643、max_tokens 1024（fast/synthesis）/2048（deep 调查）、"
      "greedy/do_sample=False、non-thinking 模板开关与无工具/带工具协议解析必须映射一致；(6) 显存调度：`gpu_memory_utilization`、"
      "max_model_len、KV cache 预算需在 32GB/48GB/80GB 实测，避免长上下文/多图 prefill 激活 OOM。"
      "不同 attention/采样内核会带来数值差异，需按本报告 §4.2 同样的首次分歧与行为对照口径复核。")
    A("- 剩余优化方向（按优先度）：(1) **推理后端升级**：在独立 venv/容器验证 vLLM（或 SGLang/FlashAttention）连续批处理、paged KV、prefix caching；"
      "这是突破当前 HF 批量权重读取/逐行 attention 开销与固定长度 EOS 浪费的最直接方向；"
      "(2) **跨轮前缀 KV 复用**：本次重复前缀估计占输入 token 比例高（见 §2.2），若安全复用需处理多模态 token、动态追加与证据图变化，"
      "需严格验证等价并保留基线回退；(3) **HF 后端进一步批处理**：实现自定义 decode 循环提前移除已完成序列、减少逐层 Python/小 kernel 调用、"
      "并避免长 prefill 的 padding 计算；当前实测 decode 批量收益有限且显存/激活余量约束明显；"
      "(4) **专家在线成本**：TruFor 每图子进程冷启动约 8s，在真实在线口径占显著比例，可做常驻 worker/子进程复用与缓存校验；"
      "(5) 图像加载缓存/预处理缓存与异步保存、证据渲染与 GPU 生成流水线重叠已在多会话并发中部分实现，可继续减少 CPU 残差。")
    A("")
    A("## 8. 结论与建议")
    A("")
    best_fast = best.get("fast")
    best_deep = best.get("deep")
    if best_fast and best_deep:
        wf = best_fast[1].get("speedup_wall_total") or 0
        wd = best_deep[1].get("speedup_wall_total") or 0
        A(f"- 实测加速：快判最佳 `{best_fast[0]}` 相对基线墙钟 {f(wf,2)}x（去加载稳态 {f(best_fast[1].get('speedup_steady_wall_excl_load'),2)}x，"
          f"会话合计稳态 {f(best_fast[1].get('speedup_adjusted_sessions'),2)}x，GPU decode tok/s {f(best_fast[1].get('gpu_decode_tokens_per_s_speedup'),2)}x）；"
          f"深判最佳 `{best_deep[0]}` 相对基线墙钟 {f(wd,2)}x（去加载稳态 {f(best_deep[1].get('speedup_steady_wall_excl_load'),2)}x，"
          f"会话合计稳态 {f(best_deep[1].get('speedup_adjusted_sessions'),2)}x，GPU decode tok/s {f(best_deep[1].get('gpu_decode_tokens_per_s_speedup'),2)}x）。")
        if best_any.get("deep") and best.get("deep") and best_any["deep"][0] != best["deep"][0]:
            A(f"- 深判显存保守口径：`{best_deep[0]}` 为峰值<32GB的稳定配置（墙钟 {f(wd,2)}x、峰值 "
              f"{f((runs.get(best_deep[0]) or {}).get('peak_call_vram_gb'),2)}GB）；`{best_any['deep'][0]}` 墙钟 "
              f"{f(best_any['deep'][1].get('speedup_wall_total'),2)}x 但峰值 "
              f"{f((runs.get(best_any['deep'][0]) or {}).get('peak_call_vram_gb'),2)}GB（接近32GB卡容量、使用修复前激进显存余量），不作为推荐基准。")
        if wf < 2.0 or wd < 2.0:
            A("- **未达到初步 2–4× 整体吞吐目标（以实测为准）**：当前 32GB vGPU + HF 批量路径只实现有限加速。"
              "剩余瓶颈：单流 decode 受权重/显存带宽与 GPU 份额限制（基线约 20–25 tok/s）；HF 批量虽提升 decode 聚合吞吐，"
              "但前向 GEMM/逐行 attention 小核开销、prefill 不随批量摊销且 padding 增加计算、已完成序列仍继续 decode 到最长 EOS、"
              "行为分歧改变输出 token 数，以及显存安全限制长上下文批量；这些使端到端墙钟收益远低于理论 decode 批量上限。"
              "vLLM/连续批处理/paged KV/prefix caching 是后续最值得投入的方向（但当前环境不能低成本安装验证）。")
        else:
            A("- 已达到/超过初步 2–4× 整体吞吐目标（以实测为准）；仍需注意行为差异与长上下文显存约束。")
    rec_fast = (best.get("fast") or (None, {}))[1]
    rec_deep = (best.get("deep") or (None, {}))[1]
    rec_cf = (runs.get((best.get("fast") or [None])[0]) or {}).get("concurrency")
    rec_cd = (runs.get((best.get("deep") or [None])[0]) or {}).get("concurrency")
    A(f"- 推荐运行配置：吞吐优先时快判用 `--runtime shared_batch --concurrency {rec_cf} --max-batch {rec_cf} "
      f"--batch-window-ms 500 --memory-safe --image-cache --release-mode none`，深判用 `--concurrency {rec_cd} --max-batch {rec_cd}` 同参数；"
      "若更关注单图延迟/减少排队可降并发或用 c2；默认回退 `--runtime baseline --release-mode per_sample` 可复现原版结果。"
      "若正式评测要求逐字复现原版 greedy 行为，当前仅单流 c1 保持输出一致，批量 c2/c4 必须做行为回归或等待后端升级。")
    A("- 是否值得升级 GPU：当前 32GB 可运行 c1/c2/c4 并完成本轮基准；由于端到端收益主要受 decode 权重/带宽与批量核效率限制，"
      "**若目标是 200/1000 图正式大规模且要求 2× 以上吞吐，建议优先升级到更高显存带宽/更强算力的 GPU（48GB/80GB 同时解决长上下文并发容量），"
      "并优先在目标卡验证 vLLM 连续批处理**；若仅需保持原版行为或吞吐要求不高，当前 32GB 可继续用作基准与回退，不必单独为显存容量升级。")
    changed_any = any((c.get("behavior") or {}).get("n_behavior_changed", 0) for c in comps.values())
    A("- 是否开展完整60图行为回归："
      + ("本次 12 图已观察到批处理路径的数值/行为差异（见 §4.2 首次分歧与样本），若要把 c2/c4 批处理优化用于正式评测，"
         "**值得且需要先做完整 60 图（或至少覆盖多数据集/多专家路径）行为回归**；"
         if changed_any else
         "本次 12 图未观察到批处理路径行为差异，但仍需在正式采用前对目标并发/长上下文做扩大验证；")
      + "若继续以 baseline/c1 作为正式结果，则当前 12 图足以证明单流工程改动不改变输出，可暂不扩大回归。"
      "本轮未开展 60/200 图正式评测，仅完成 12 图对照并停止等待复核。")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "hardware_estimates.json").write_text(
        json.dumps(estimates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'report.md'} and hardware_estimates.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
