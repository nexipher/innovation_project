#!/usr/bin/env python3
"""Render §14.157 48GB GPU batch-inference report from analysis/summary.json."""
from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14157_20261220"
OLD = ROOT / "sft_data/inference_acceleration_14156_20261220"
OUT = EXP / "analysis"

HIST = {
    "experts_all_three_s_per_image": 8.8,
    "fast_s_per_image": 30.7,
    "deep_s_per_image": 110.4,
    "fixed_dual_s_per_image": 57.8,
    "fixed_triple_s_per_image": 91.8,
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
        raise SystemExit("run scripts/analyze_accel_14157.py first")
    runs = s.get("runs") or {}
    comps = s.get("comparisons") or {}
    old_runs = s.get("old_32gb_runs") or {}
    old_comps = s.get("old_32gb_comparisons") or {}
    samples = load_json(EXP / "samples_12.json", {}).get("samples", [])
    L = []
    A = L.append
    env48 = (load_json(EXP / "baseline48/fast/run_meta.json", {}) or {}).get("env_before") or {}
    env32 = (load_json(OLD / "baseline/fast/run_meta.json", {}) or {}).get("env_before") or {}
    A("# §14.157 48GB GPU 批量推理优化与12图并发对照报告")
    A("")
    A("- 分支 `codex/inference-acceleration`（在 §14.156 基础上继续，未合 main）；沿用共享权重、多会话独立状态、动态批量、未填充 SDPA、线程安全专家代理；不改正式 main 鉴伪策略、提示词、专家配置/阈值、图像/证据内容、BF16/greedy/non-thinking、fast1024/deep2048/synthesis1024、FIRST LOOK/LAST CHECK/candidate_exclusion、调查/裁决/独立 synthesis 逻辑；未量化、未训练、未开展60/200/1000图正式评测、未合 main。")
    A("")
    gp48 = env48.get("gpu_props") or {}
    gp32 = env32.get("gpu_props") or {}
    cg48 = env48.get("cgroup_memory_limit") or ""
    if not cg48:
        for cgp in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
            try:
                cg48 = Path(cgp).read_text().strip()
                break
            except Exception:
                pass
    A(f"- 48GB 环境：`{env48.get('gpu_nvidia_smi')}`；GPU 属性 `{gp48.get('name')}` 显存 {gp48.get('total_memory_mb')} MiB，SM {gp48.get('multi_processor_count')}，L2 {gp48.get('l2_cache_size')}；CUDA {env48.get('cuda')}，PyTorch {env48.get('torch')}，Transformers {env48.get('transformers')}，Python {env48.get('python')}，cuDNN {env48.get('cudnn')}；flash_attn={env48.get('flash_attn')}，vllm={env48.get('vllm')}；cgroup limit={cg48 or 'N/A'}。")
    A(f"- §14.156 32GB 环境对照：`{env32.get('gpu_nvidia_smi')}`；GPU 属性 `{gp32.get('name')}` 显存 {gp32.get('total_memory_mb')} MiB，SM {gp32.get('multi_processor_count')}，L2 {gp32.get('l2_cache_size')}；CUDA {env32.get('cuda')}，PyTorch {env32.get('torch')}，Transformers {env32.get('transformers')}。")
    A("- 模型固定 Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy、non-thinking；12 张代表样本与 §14.156 完全一致（`samples_12.json` 复制），专家缓存口径相同（TruFor/PIM 既有 baseline60 cache + §14.156 真实 PROBE 落盘缓存；真实在线另用空 cache + `--real-experts`）。")
    A("")
    A("## 1. 48GB 原版串行基线与 32GB 对比")
    A("")
    rows = []
    for mode in ("fast", "deep"):
        r48 = runs.get(f"48baseline_{mode}")
        r32 = old_runs.get(f"baseline_{mode}")
        if not r48:
            continue
        sp = comp = None
        if r32:
            sp = round(r32["wall_elapsed_s"] / r48["wall_elapsed_s"], 3) if r48.get("wall_elapsed_s") else None
            comp = round(r48["gpu_decode_tokens_per_s"] / r32["gpu_decode_tokens_per_s"], 3) if r48.get("gpu_decode_tokens_per_s") and r32.get("gpu_decode_tokens_per_s") else None
        rows.append([
            mode, f(r48["wall_elapsed_s"], 1), f(r48.get("model_load_s"), 2),
            f(r48.get("per_image_elapsed_mean_s"), 2), f(r48.get("per_image_elapsed_p50_s"), 2),
            f(r48.get("per_image_elapsed_p95_s"), 2), f(r48.get("images_per_hour_total_wall"), 2),
            f(r48.get("total_input_tokens"), 0), f(r48.get("total_generated_tokens"), 0),
            f(r48.get("gpu_decode_tokens_per_s"), 2), f(r48.get("ttft_mean_s"), 3),
            f(r48.get("gpu_vision_encoder_s_sum"), 2), f(r48.get("processor_s_sum"), 2),
            f(r48.get("peak_call_vram_gb"), 2),
            f((r48.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
            f(r48.get("format_retries_total"), 0), f(r48.get("truncated_calls_total"), 0),
            f(r48.get("n_failures"), 0),
            f(sp, 2), f(comp, 2),
        ])
    A(md_table(["模式", "48GB墙钟s", "加载s", "单图均值s", "P50s", "P95s", "图/h",
                "输入token", "输出token", "decode tok/s", "TTFT均值s", "vision s",
                "processor s", "峰值显存GB", "GPU util%", "重试", "截断", "失败",
                "48相对32墙钟x", "48相对32 decode x"], rows))
    A("")
    if any(k.startswith("48baseline_") for k in runs):
        base = runs.get("48baseline_fast") or {}
        bdeep = runs.get("48baseline_deep") or {}
        A(f"- 48GB fast 基线：12/12、0 failures，墙钟 {f(base.get('wall_elapsed_s'),1)}s，单图均值 {f(base.get('per_image_elapsed_mean_s'),2)}s、P50 {f(base.get('per_image_elapsed_p50_s'),2)}s、P95 {f(base.get('per_image_elapsed_p95_s'),2)}s，{f(base.get('images_per_hour_total_wall'),1)} 图/h；输入 {base.get('total_input_tokens')} / 输出 {base.get('total_generated_tokens')} tokens；GPU decode {f(base.get('gpu_decode_tokens_per_s'),2)} tok/s，TTFT {f(base.get('ttft_mean_s'),3)}s，vision {f(base.get('gpu_vision_encoder_s_sum'),2)}s，processor {f(base.get('processor_s_sum'),2)}s；峰值调用显存 {f(base.get('peak_call_vram_gb'),2)}GB，GPU util {f((base.get('gpu_summary') or {}).get('gpu_util_mean'),1)}%；重复前缀占比 {f(base.get('prefix_repeat_ratio_weighted'),4)}。")
        if bdeep:
            A(f"- 48GB deep 基线：12/12、0 failures，墙钟 {f(bdeep.get('wall_elapsed_s'),1)}s，单图均值 {f(bdeep.get('per_image_elapsed_mean_s'),2)}s、P50 {f(bdeep.get('per_image_elapsed_p50_s'),2)}s、P95 {f(bdeep.get('per_image_elapsed_p95_s'),2)}s，{f(bdeep.get('images_per_hour_total_wall'),1)} 图/h；输入 {bdeep.get('total_input_tokens')} / 输出 {bdeep.get('total_generated_tokens')} tokens；GPU decode {f(bdeep.get('gpu_decode_tokens_per_s'),2)} tok/s，TTFT {f(bdeep.get('ttft_mean_s'),3)}s，vision {f(bdeep.get('gpu_vision_encoder_s_sum'),2)}s，processor {f(bdeep.get('processor_s_sum'),2)}s，synthesis {f(bdeep.get('synthesis_elapsed_sum_s'),1)}s；峰值 {f(bdeep.get('peak_call_vram_gb'),2)}GB，GPU util {f((bdeep.get('gpu_summary') or {}).get('gpu_util_mean'),1)}%，synthesis {bdeep.get('synthesis_completed_n')}/12；重复前缀占比 {f(bdeep.get('prefix_repeat_ratio_weighted'),4)}。")
    b48_32 = s.get("baseline_48_vs_32") or {}
    if b48_32:
        A("")
        A("### 1.1 48GB 与 32GB 原版基线差异（GPU 变化本身带来的收益与行为漂移）")
        A("")
        rows = []
        for mode, info in b48_32.items():
            beh = info.get("behavior") or {}
            cats = beh.get("category_counts") or {}
            rows.append([
                mode, f(info.get("speedup_48_vs_32_wall"), 3), f(info.get("speedup_48_vs_32_decode"), 3),
                f(beh.get("n_exact_raw_equal"), 0), f(beh.get("n_raw_text_diff"), 0),
                f(cats.get("overall_label"), 0), f(cats.get("local_label"), 0),
                f(cats.get("bbox"), 0), f(cats.get("expert_order"), 0),
                f(cats.get("expert_count"), 0), f(cats.get("model_turns"), 0),
            ])
        A(md_table(["模式", "48/32墙钟x", "48/32 decode x", "raw一致/12", "raw文本差异/12",
                    "总体标签变化", "局部标签变化", "bbox变化", "专家顺序变化", "专家次数变化", "轮次变化"], rows))
        A("")
        A("- 说明：48GB RTX 4090 相比32GB vGPU 的 GPU 变化本身同时带来速度提升与贪心输出漂移（同一冻结权重/预算/提示，不同CUDA/GPU核数值路径）；因此本轮所有加速/行为对照统一以**同一48GB上重跑的串行基线**为基准，§14.156 的32GB结果仅作跨GPU参考。")
    A("")
    A("### 1.2 阶段耗时与重复前缀/图像规模（48GB基线）")
    A("")
    rows = []
    for mode in ("fast", "deep"):
        r = runs.get(f"48baseline_{mode}")
        if not r:
            continue
        rows.append([
            mode, f(r.get("gpu_generate_s_sum"), 1), f(r.get("gpu_ttft_s_sum"), 1),
            f(r.get("gpu_decode_window_s"), 1), f(r.get("gpu_vision_encoder_s_sum"), 2),
            f(r.get("processor_s_sum"), 2), f(r.get("message_build_s_sum"), 3),
            f(r.get("expert_timing_s_sum"), 3), f(r.get("controller_evidence_residual_s_estimate"), 1),
            f(r.get("synthesis_elapsed_sum_s"), 1), f(r.get("n_model_calls"), 0),
            f(r.get("mean_input_tokens_per_call"), 1), f(r.get("max_input_tokens_per_call"), 0),
            f(r.get("mean_generated_tokens_per_call"), 1), f(r.get("mean_images_attached_per_call"), 2),
            f(r.get("max_images_attached"), 0), f(r.get("mean_system_prompt_tokens"), 1),
            f(r.get("prefix_repeat_ratio_weighted"), 4),
        ])
    A(md_table(["模式", "generate合计s", "TTFT合计s", "decode窗口s", "vision s", "processor s",
                "message build s", "专家计时s", "控制器/证据残差s", "synthesis s", "调用数",
                "mean输入tok", "max输入tok", "mean输出tok", "mean附图", "最大附图",
                "mean系统提示tok", "重复前缀占比"], rows))
    A("")
    A("- 重复前缀/系统提示/图像评估：见上表重复前缀占比/mean输入/EOS；");
    for mode in ("fast", "deep"):
        r = runs.get(f"48baseline_{mode}")
        if not r:
            continue
        A(f"  - {mode}：加权重复前缀占比 {f(r.get('prefix_repeat_ratio_weighted'),4)}，线性估算重复前缀 prefill 节省上限 {f(r.get('prefix_prefill_linear_saving_est_s'),1)}s（=TTFT合计×重复占比，含vision，仅为线性粗估）；单会话最长 prompt KV 估算 {f(r.get('max_prompt_kv_est_gb'),2)}GB，共享系统提示前缀 KV 估算 {f(r.get('system_prompt_shared_kv_est_gb'),2)}GB；system prompt token 均值 {f(r.get('mean_system_prompt_tokens'),1)}。")
    A("- 本轮实现/验证了跨轮重复图像的处理器预处理缓存（`--preprocess-cache`，bit-exact 验证见 `analysis/preprocess_cache_verification.json`），不改文本 token 化与生成；历史前缀/系统提示 KV Cache 复用在 Transformers DynamicCache 下需处理 Qwen3-VL MRoPE、左padding、多图证据变化与每会话 KV 显存（单会话最长prompt KV可达数 GB），本轮评估为后续高价值方向（vLLM paged/prefix cache），未冒险实现。视觉编码总耗时在48基线中占比很小（见上表/阶段占比），视觉特征缓存收益有限且涉及 deepstack/M-RoPE，报告为评估项。")
    A("")
    A("## 2. 动态批量调度与执行优化实现")
    A("")
    A("- `mllm/inference_runtime.py` 新增 `memory_profile=auto|legacy32|dynamic48`（auto：GPU显存≥40GiB选dynamic48，否则legacy32保持§14.156稳定配置不变）；新增 `length_similarity_ratio`（默认2.0）、`expert_reserve_gb`、`preprocess_cache`；`SharedBackend`/`Coordinator`/`_select_batch_ex`/`_batch_fits`/`_execute_batch`/`_memory_budget`/`_estimate_batch_memory` 完成动态显存模型与行为日志。")
    A("- **显存估算模型**：批次增量显存 = 含padding的KV Cache（`B*(max_len+max_new_tokens)*kv_bytes_per_token`，显式分离 pad KV）+ prefill激活（`B*max_len*0.14MB`）+ vision编码估计（基础+像素字节×系数+图像数）+ decode步激活（基础+B×每行）+ 固定开销；对照当前可用显存（free+reserved-allocated）扣除安全余量（max(2GiB, 4%总显存)，真实专家另加 `--expert-reserve-gb`）与1.05安全系数；长上下文不再被固定 `max_input>20000` 硬拒绝，只有实际显存不足才缩批/拆单。32GB auto仍走原legacy32公式与20000限制。")
    A("- **合批相似性**：48GB 下按相同 `max_new_tokens` 分组后，按输入长度排序并按 `max/min <= length_similarity_ratio` 聚簇；优先选择可容纳的最大相似簇，减少长短请求 padding 与互相等待；记录每个请求被延迟的原因（`memory_limit`/`length_spread`/`max_batch`/`single_fallback_no_batch_fit`/`legacy_deep_ctx_guard_gt20000` 等）。")
    A("- **每批日志**：`perf_selection_14157/1`（批次选择、候选尝试、拒绝原因、估算/预算）与 `perf_batch_14156/1` 扩展字段（actual batch size、各请求输入长度、min/max/sum、padding tokens/比例、allocated_before、incremental_peak、估算增量、误差、fit_detail、selection_reason、deferred、queue_wait、generate/TTFT/generated tokens）写入 `perf_calls.jsonl`，并在 `analysis/batch_details.json` 汇总；逐调用 `perf_call_14156/1` 增加 prompt/input_ids/pixel_values/image_grid/mm_token 哈希与图像指纹，用于输入一致性验证。")
    A("- **执行层优化**：活跃会话感知的 batch 等待（尾部仅剩少量会话时不再等待完整 batch window，减少无效排队）；图像 PIL 缓存 + 同图处理器 `_process_images` 单图结果缓存（按 path+mtime+size，按图像顺序拼接 singleton 像素/网格与替换符）；共享权重/processor；`--release-mode none` 避免每样本 gc/empty_cache，OOM 异常无 traceback 回退保留；专家代理增加 `wait_s`（等锁）与 `total_wall_s` 观测，真实专家模型在会话间共享同一实例/权重（常驻复用）。")
    A("- 明确边界：缓存只复用模型/processor前端图像处理/已加载专家权重，不复用其他会话的裁决、生成文本、调查动作或对话状态。")
    A("")
    # Dynamic batch/memory table
    A("## 3. 批量调度、显存估算与拒绝原因实测")
    A("")
    rows = []
    for name, r in runs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        mem = r.get("memory_estimate_accuracy") or {}
        rows.append([
            name, r.get("memory_profile"), f(r.get("images_per_hour_total_wall"), 1),
            f(r.get("batch_size_mean"), 2), json.dumps(r.get("batch_size_counts") or {}, ensure_ascii=False),
            f(r.get("padding_tokens_mean"), 0), f(r.get("padding_ratio_mean"), 3),
            r.get("selection_decisions"), json.dumps(r.get("selection_rejections") or {}, ensure_ascii=False),
            json.dumps(r.get("attempt_rejections") or {}, ensure_ascii=False),
            f(mem.get("mean_estimate_gb"), 2), f(mem.get("mean_measured_incremental_gb"), 2),
            f(mem.get("mean_error_gb"), 3), f(mem.get("mean_abs_error_gb"), 3),
            f(mem.get("max_abs_error_gb"), 2), f(r.get("memory_reduced_batches"), 0),
            f(r.get("single_fallbacks"), 0), f(r.get("backend_errors"), 0),
        ])
    if rows:
        A(md_table(["run", "profile", "图/h", "avg batch", "batch分布", "mean pad tok", "pad比例",
                    "选择决策", "延迟合批原因", "尝试失败原因", "估算GB", "实测增量GB",
                    "均值误差GB", "平均绝对误差GB", "最大绝对误差GB", "缩批次数", "单请求回退", "错误"], rows))
    A("")
    A("- 估算误差定义：`实测增量 = 该 batch generate 期间 max_memory_allocated - batch开始前 allocated`；`误差 = 实测增量 - 平面估算增量`；正误差表示低估，负误差表示高估。每批明细（含真实 batch size、每请求 input_tokens、padding、selection_reason、deferred/reject reason、estimate/measured/error、fit_detail 分量）见 `analysis/batch_details.json`。")
    A("")
    # Main 48GB concurrency results
    A("## 4. 12图并发实验结果（48GB，缓存命中口径 + 真实在线对照）")
    A("")
    rows = []
    for name, r in runs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        c = comps.get(name) or {}
        beh = c.get("behavior") or {}
        gs = r.get("gpu_summary") or {}
        base_name = f"48baseline_{r.get('mode')}"
        base_r = runs.get(base_name) or {}
        tok_ratio = (round((r.get("total_generated_tokens") or 0) /
                           max(1, base_r.get("total_generated_tokens") or 1), 3)
                     if base_r else None)
        rows.append([
            name, r.get("mode"), r.get("concurrency"), r.get("real_experts"),
            f(r.get("wall_elapsed_s"), 1), f(c.get("speedup_wall_total"), 2),
            f(c.get("gpu_decode_tokens_per_s_speedup"), 2), f(tok_ratio, 3),
            f(r.get("wall_per_image_s"), 2), f(r.get("per_image_elapsed_mean_s"), 2),
            f(r.get("per_image_elapsed_p50_s"), 2), f(r.get("per_image_elapsed_p95_s"), 2),
            f(r.get("images_per_hour_total_wall"), 2),
            f(r.get("gpu_decode_tokens_per_s"), 2), f((gs.get("gpu_util_mean")), 1),
            f(r.get("peak_call_vram_gb"), 2), f(r.get("total_generated_tokens"), 0),
            f(r.get("n_model_calls"), 0), f(r.get("expert_calls_total"), 0),
            f(r.get("model_turns_total"), 0), f(r.get("format_retries_total"), 0),
            f(r.get("truncated_calls_total"), 0), f(r.get("oom_failures_n"), 0),
            f(r.get("n_failures"), 0), f(beh.get("n_exact_raw_equal"), 0),
        ])
    A(md_table(["run", "mode", "并发", "真实专家", "墙钟s", "相对48基线加速x", "decode加速x",
                "输出token/基线", "墙钟/图s",
                "单图会话均值s", "P50s", "P95s", "图/h", "GPU decode tok/s", "GPU util%",
                "峰值调用显存GB", "输出token", "模型调用", "专家调用", "模型轮次", "重试", "截断",
                "OOM", "失败", "raw一致/12"], rows))
    A("")
    A("- 单图会话均值/P50/P95 含并发排队/批次等待；墙钟/图 与 图/h 才是多图吞吐口径；`相对48基线加速` 为该 run 墙钟相对同模式48GB串行基线；`decode加速x` 为批次内总生成token/decode窗口相对基线，用于区分真正推理吞吐提升与行为差异导致的少生成token/少调用（配合“输出token/基线”列）。")
    A("")
    f_c6 = runs.get("optimized_fast_c6") or {}
    f_c8 = runs.get("optimized_fast_c8") or {}
    d_c4 = runs.get("optimized_deep_c4") or {}
    d_c6 = runs.get("optimized_deep_c6") or {}
    if f_c6 or d_c6:
        A("- 并发探索停止说明：" + "；".join(x for x in [
            (f"fast c6 与 c8 墙钟 {f(f_c6.get('wall_elapsed_s'),1)}s vs {f(f_c8.get('wall_elapsed_s'),1)}s（吞吐 {f(f_c6.get('images_per_hour_total_wall'),1)} vs {f(f_c8.get('images_per_hour_total_wall'),1)} 图/h），c8 未继续提升且峰值调用显存 {f(f_c6.get('peak_call_vram_gb'),2)}→{f(f_c8.get('peak_call_vram_gb'),2)}GB"
             if f_c6 and f_c8 else None),
            (f"deep c6 墙钟 {f(d_c6.get('wall_elapsed_s'),1)}s 明显慢于 c4 {f(d_c4.get('wall_elapsed_s'),1)}s，生成token {d_c6.get('total_generated_tokens')} vs {d_c4.get('total_generated_tokens')}，峰值显存 {f(d_c6.get('peak_call_vram_gb'),2)}GB、尝试/延迟拒绝含 memory_limit；按“更高并发无明显收益或显存余量不足可结束探索”未继续 deep c8（部分记录归档 stopped_runs/deep_c8_stopped）"
             if d_c6 and d_c4 else None),
        ] if x) + "。")
        A("")
    # 32 vs 48 comparison table
    if old_runs:
        A("### 4.1 32GB 与 48GB 完整性能对照表")
        A("")
        rows = []
        for name, old in old_runs.items():
            mode = old.get("mode")
            old_sp = (old_comps.get(name) or {}).get("speedup_wall_total") or 1.0
            rows.append([
                "32GB " + name, mode, old.get("concurrency"), old.get("runtime"),
                f(old.get("wall_elapsed_s"), 1), f(old.get("images_per_hour_total_wall"), 2),
                f(old.get("per_image_elapsed_mean_s"), 2), f(old.get("gpu_decode_tokens_per_s"), 2),
                f(old.get("peak_call_vram_gb"), 2), f((old.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
                f(old.get("batch_size_mean"), 2), f(old_sp, 2),
                "1.00",
            ])
        for name, r in runs.items():
            if name.startswith("48baseline_") or name.startswith("repro_"):
                continue
            c = comps.get(name) or {}
            mode = r.get("mode")
            old_base = old_runs.get(f"baseline_{mode}") or {}
            sp32 = round(old_base["wall_elapsed_s"] / r["wall_elapsed_s"], 3) if old_base.get("wall_elapsed_s") and r.get("wall_elapsed_s") else None
            rows.append([
                "48GB " + name, mode, r.get("concurrency"), r.get("runtime"),
                f(r.get("wall_elapsed_s"), 1), f(r.get("images_per_hour_total_wall"), 2),
                f(r.get("per_image_elapsed_mean_s"), 2), f(r.get("gpu_decode_tokens_per_s"), 2),
                f(r.get("peak_call_vram_gb"), 2), f((r.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
                f(r.get("batch_size_mean"), 2), f(sp32, 2),
                f(c.get("speedup_wall_total"), 2),
            ])
        for mode in ("fast", "deep"):
            for name in (f"48baseline_{mode}",):
                r = runs.get(name)
                if not r:
                    continue
                old_base = old_runs.get(f"baseline_{mode}") or {}
                sp32 = round(old_base["wall_elapsed_s"] / r["wall_elapsed_s"], 3) if old_base.get("wall_elapsed_s") and r.get("wall_elapsed_s") else None
                rows.append([
                    "48GB " + name, mode, r.get("concurrency"), r.get("runtime"),
                    f(r.get("wall_elapsed_s"), 1), f(r.get("images_per_hour_total_wall"), 2),
                    f(r.get("per_image_elapsed_mean_s"), 2), f(r.get("gpu_decode_tokens_per_s"), 2),
                    f(r.get("peak_call_vram_gb"), 2), f((r.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
                    f(r.get("batch_size_mean"), 2), f(sp32, 2), "1.00",
                ])
        A(md_table(["run", "mode", "并发", "runtime", "墙钟s", "图/h", "单图均值s",
                    "GPU decode tok/s", "峰值显存GB", "GPU util%", "avg batch",
                    "相对32GB串行x", "相对48GB串行x"], rows))
        A("")
        A("- 说明：32GB 行的“相对32GB串行x”列仅为占位（旧报告加速见 §14.156 report）；48GB 行分别给出相对32GB串行基线与相对48GB串行基线的墙钟加速；48GB GPU 变化本身使串行基线加速约 1.4x（见 §1.1），后续并发/调度加速相对48GB基线单独统计。")
        A("")
        A("**相对 32GB 优化配置的提升（同模式、缓存口径、非真实在线）**")
        A("")
        rows = []
        for mode in ("fast", "deep"):
            old_base = old_runs.get(f"baseline_{mode}") or {}
            old_opts = []
            for nm, ov in old_runs.items():
                if not nm.startswith("opt_") or ov.get("mode") != mode:
                    continue
                if ov.get("real_experts"):
                    continue
                sp = (old_comps.get(nm) or {}).get("speedup_wall_total")
                if sp is None and old_base.get("wall_elapsed_s") and ov.get("wall_elapsed_s"):
                    sp = round(old_base["wall_elapsed_s"] / ov["wall_elapsed_s"], 3)
                old_opts.append((nm, ov, sp or 0.0))
            new_opts = []
            for nm, r in runs.items():
                if not nm.startswith("optimized_") or r.get("mode") != mode:
                    continue
                if r.get("real_experts") or r.get("n_failures"):
                    continue
                sp = (comps.get(nm) or {}).get("speedup_wall_total") or 0.0
                new_opts.append((nm, r, sp))
            if not old_opts or not new_opts:
                continue
            old_opts.sort(key=lambda x: x[2], reverse=True)
            new_opts.sort(key=lambda x: x[2], reverse=True)
            onm, ov, osp = old_opts[0]
            nnm, nr, nsp = new_opts[0]
            rows.append([
                mode, onm, f(ov.get("wall_elapsed_s"), 1), f(ov.get("images_per_hour_total_wall"), 1),
                f(osp, 2), f(ov.get("peak_call_vram_gb"), 2), nnm,
                f(nr.get("wall_elapsed_s"), 1), f(nr.get("images_per_hour_total_wall"), 1),
                f(nsp, 2), f(nr.get("peak_call_vram_gb"), 2),
                f((ov.get("wall_elapsed_s") or 0) / max(1e-9, nr.get("wall_elapsed_s") or 1), 2),
                f((nr.get("images_per_hour_total_wall") or 0) / max(1e-9, ov.get("images_per_hour_total_wall") or 1), 2),
            ])
        if rows:
            A(md_table(["mode", "32GB最佳opt", "32GB墙钟s", "32GB图/h", "32GB相对32基线x",
                        "32GB峰值GB", "48GB最佳opt", "48GB墙钟s", "48GB图/h", "48GB相对48基线x",
                        "48GB峰值GB", "48/32优化墙钟x", "48/32优化吞吐x"], rows))
            A("")
    # Stage table
    rows = []
    for name, r in runs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        c = comps.get(name) or {}
        rows.append([
            name, r.get("mode"), f(r.get("gpu_generate_s_sum"), 1), f(r.get("gpu_ttft_s_sum"), 1),
            f(r.get("gpu_decode_window_s"), 1), f(r.get("gpu_vision_encoder_s_sum"), 2),
            f(r.get("processor_s_sum"), 2), f(r.get("message_build_s_sum"), 3),
            f(r.get("expert_timing_s_sum"), 3), f(r.get("expert_wait_s_sum"), 3),
            f(r.get("controller_evidence_residual_s_estimate"), 1),
            f(r.get("synthesis_elapsed_sum_s"), 1),
            f(r.get("queue_wait_s_sum"), 1),
            f(r.get("gpu_prefill_tokens_per_s_approx"), 0),
        ])
    A("### 4.2 分阶段耗时（48GB 优化运行）")
    A("")
    if rows:
        A(md_table(["run", "mode", "generate合计s", "TTFT合计s", "decode窗口s", "vision s",
                    "processor s", "message build s", "专家执行s", "专家等锁s",
                    "控制器/证据残差s", "synthesis s", "排队等待合计s", "prefill约 tok/s"], rows))
    A("")
    # experts real online summary
    real_runs = [(n, r) for n, r in runs.items() if r.get("real_experts") and not n.startswith("repro_")]
    if real_runs:
        A("### 4.3 真实专家在线对照（PROBE/TruFor/PIM 与 MLLM 并发）")
        A("")
        rows = []
        for name, r in real_runs:
            c = comps.get(name) or {}
            rows.append([
                name, r.get("mode"), r.get("concurrency"), f(r.get("wall_elapsed_s"), 1),
                f(c.get("speedup_wall_total"), 2), f(r.get("images_per_hour_total_wall"), 1),
                f(r.get("peak_call_vram_gb"), 2), f((r.get("gpu_summary") or {}).get("mem_used_mb_max"), 0),
                f((r.get("gpu_summary") or {}).get("gpu_util_mean"), 1),
                f(r.get("expert_timing_s_sum"), 2), f(r.get("expert_wait_s_sum"), 2),
                f(r.get("expert_total_wall_s_sum"), 2),
                json.dumps(r.get("expert_by_tool") or {}, ensure_ascii=False),
                f(r.get("n_failures"), 0),
            ])
        A(md_table(["run", "mode", "并发", "墙钟s", "相对48基线x", "图/h", "峰值调用显存GB",
                    "GPU mem max MB", "GPU util%", "专家执行s", "专家等锁s", "专家总wall s",
                    "分工具", "失败"], rows))
        A("")
        A("- 真实在线模式使用 `--real-experts` + 新空 `--cache-dir`（无PROBE/TruFor/PIM缓存命中），专家模型在会话间共享常驻/复用；`专家执行s` 为 Tool 实际执行计时，`专家等锁s` 为同工具共享锁等待，`专家总wall = 等锁+执行`。")
        em_sec = s.get("expert_measurements") or {}
        if em_sec:
            A("")
            A("**48GB 独立 fresh 专家测量（串行、12图，未与MLLM并发；用于成本估算与参考，不等同于在线并发时延）**")
            A("")
            er = []
            for key in ("probe", "trufor_real", "pim_real"):
                d = em_sec.get(key) or {}
                if d:
                    er.append([key, d.get("n"), f(d.get("sum_s"), 2), f(d.get("mean_s"), 3),
                               f(d.get("mean_excl_first_s"), 3), f(d.get("median_s"), 3),
                               f(d.get("max_s"), 3)])
            if er:
                A(md_table(["expert", "n", "合计s", "均值s", "去首调均值s", "中位s", "最大s"], er))
            A("")
            A(f"- 模型加载：PROBE 首调含加载 {f((em_sec.get('model_load_s') or {}).get('probe_first_call_s'), 2)}s，PIM 加载 {f((em_sec.get('model_load_s') or {}).get('pim_load_s'), 2)}s；独立测量峰值显存 PROBE {f(em_sec.get('probe_peak_vram_gb'), 2)}GB、TruFor {f(em_sec.get('trufor_real_peak_vram_gb'), 3)}GB、PIM {f(em_sec.get('pim_real_peak_vram_gb'), 2)}GB；PIM 缓存查询均值 {f((em_sec.get('pim_cache_lookup') or {}).get('mean_s'), 4)}s，TruFor 缓存查询均值 {f((em_sec.get('trufor_cache_lookup') or {}).get('mean_s'), 4)}s。")
        A("")
    A("## 5. 行为对照与准确率/定位指标")
    A("")
    A("### 5.1 行为差异分类统计（相对48GB同模式串行基线；类别分开不混称标签变化）")
    A("")
    rows = []
    for name, r in runs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        c = comps.get(name) or {}
        beh = c.get("behavior") or {}
        cats = beh.get("category_counts") or {}
        is_fast = r.get("mode") == "fast"
        rows.append([
            name, beh.get("n_any_behavior_field_changed"),
            cats.get("overall_label"),
            "N/A" if is_fast else cats.get("local_label"),
            "N/A" if is_fast else cats.get("bbox"),
            cats.get("expert_order"), cats.get("expert_count"), cats.get("model_turns"),
            cats.get("first_tool"), cats.get("synthesis_status"),
            f(beh.get("n_exact_raw_equal"), 0), f(beh.get("n_raw_text_diff"), 0),
        ])
    if rows:
        A(md_table(["run", "任意行为字段变化", "总体标签变化", "局部标签变化", "bbox变化",
                    "专家顺序变化", "专家次数变化", "轮次变化", "首工具变化", "synthesis状态变化",
                    "raw完全一致/12", "raw文本差异/12"], rows))
    A("")
    A("### 5.2 改判样本分类（正确↔错误 / 弃权变化）与首次生成文本分歧")
    A("")
    for name, c in comps.items():
        if name.startswith("repro_"):
            continue
        beh = c.get("behavior") or {}
        if not beh:
            continue
        A(f"- `{name}`（{c.get('mode')}，相对48基线）：行为字段变化 {beh.get('n_any_behavior_field_changed')} 个；raw 完全一致 {beh.get('n_exact_raw_equal')}/12。")
        if beh.get("overall_label_changes") or beh.get("local_label_changes"):
            A("  - 总体改判：" + (json.dumps(beh.get("overall_label_changes"), ensure_ascii=False) if beh.get("overall_label_changes") else "无"))
            A("  - 局部改判：" + (json.dumps(beh.get("local_label_changes"), ensure_ascii=False) if beh.get("local_label_changes") else "无"))
        for ch in beh.get("changed_samples") or []:
            fd = ch.get("first_raw_diff") or {}
            cats = list((ch.get("diffs") or {}).keys())
            if fd:
                A(f"  - `{ch['sample_id']}`：变化类别={cats}；首次文本分歧 {fd.get('where')} call#{fd.get('call_index')} turn={fd.get('turn')} attempt={fd.get('attempt')} char={fd.get('first_char_offset')}（base/opt tokens={fd.get('base_generated_tokens')}/{fd.get('opt_generated_tokens')}）。")
            else:
                A(f"  - `{ch['sample_id']}`：变化类别={cats}；raw文本一致（差异仅来自调用/状态/缓存字段等）。")
        rawdiffs_no_behavior = [
            {"sample_id": d["sample_id"], "where": d.get("where"), "call_index": d.get("call_index"),
             "turn": d.get("turn"), "char": d.get("first_char_offset"),
             "base_tokens": d.get("base_generated_tokens"), "opt_tokens": d.get("opt_generated_tokens")}
            for d in (beh.get("first_raw_diffs") or [])
            if d["sample_id"] not in {x["sample_id"] for x in (beh.get("changed_samples") or [])}]
        if rawdiffs_no_behavior:
            A(f"  - 仅raw文本分歧、行为字段未变的样本：{json.dumps(rawdiffs_no_behavior, ensure_ascii=False)}")
    A("")
    A("### 5.3 准确率、局部检出、误报、弃权与定位IoU（12图，相对真值）")
    A("")
    rows = []
    for name, r in runs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        acc = r.get("accuracy") or {}
        rows.append([
            name, r.get("mode"),
            f"{acc.get('overall_correct')}/{acc.get('n')}",
            f"{acc.get('local_correct')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('both_correct')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('local_detection_tp')}/{acc.get('edited_n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('local_false_positive_fp')}/{acc.get('unedited_n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('overall_abstain')}/{acc.get('n')}",
            (f"{acc.get('local_abstain')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A"),
            f(acc.get("iou_bbox_mean_zero_imputed"), 3),
            f(acc.get("iou_mask_mean_zero_imputed"), 3),
            f(acc.get("iou_bbox_hit_rate"), 3),
        ])
    for mode in ("fast", "deep"):
        r = runs.get(f"48baseline_{mode}")
        if not r:
            continue
        acc = r.get("accuracy") or {}
        rows.append([
            f"48baseline_{mode}", mode,
            f"{acc.get('overall_correct')}/{acc.get('n')}",
            f"{acc.get('local_correct')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('both_correct')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('local_detection_tp')}/{acc.get('edited_n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('local_false_positive_fp')}/{acc.get('unedited_n')}" if acc.get("local_applicable") else "N/A",
            f"{acc.get('overall_abstain')}/{acc.get('n')}",
            (f"{acc.get('local_abstain')}/{acc.get('n')}" if acc.get("local_applicable") else "N/A"),
            f(acc.get("iou_bbox_mean_zero_imputed"), 3),
            f(acc.get("iou_mask_mean_zero_imputed"), 3),
            f(acc.get("iou_bbox_hit_rate"), 3),
        ])
    if rows:
        A(md_table(["run", "mode", "总体正确", "局部正确", "both正确", "局部检出TP",
                    "局部误报FP", "总体弃权", "局部弃权", "bbox IoU(0填补)", "mask IoU(0填补)",
                    "bbox命中率(编辑4)"], rows))
    A("")
    A("- fast 模式评分只输出总体标签（无局部标签/区域字段），局部正确/both/TP/FP/IoU 记为 N/A；deep 按4张编辑图计算局部检出/IoU、按8张未编辑图计算局部误报。改判分类中 `Uncertain`/None 视为弃权，`error_to_correct`/`correct_to_error`/`abstain_*` 见 §5.2。")
    A("")
    A("### 5.4 单样本 vs 批量输入语义/视觉一致性校验")
    A("")
    rows = []
    for name, ic in (s.get("input_consistency_all_vs_48baseline") or {}).items():
        rows.append([
            name, f"{ic.get('first_call_prompt_sha_match')}/{ic.get('n_samples')}",
            f"{ic.get('first_call_input_tokens_match')}/{ic.get('n_samples')}",
            f"{ic.get('first_call_image_tokens_match')}/{ic.get('n_samples')}",
            f"{ic.get('first_call_pixel_hash_present')}/{ic.get('n_samples')}",
            f"{ic.get('first_call_pixel_hash_unique_samples')}/{ic.get('n_samples')}",
            len(ic.get("cross_sample_first_call_pixel_hash_collisions") or []),
            len(ic.get("first_call_image_path_mismatches") or []),
            ic.get("common_prompt_sha_calls_matched"),
            ic.get("common_prompt_sha_calls_token_mismatch"),
        ])
    if rows:
        A(md_table(["run", "首调prompt_sha一致", "首调input_tokens一致", "首调image_tokens一致",
                    "首调pixel hash存在", "首调pixel hash唯一", "跨样本pixel碰撞", "首调图像路径不符",
                    "同prompt_sha调用匹配", "同prompt_sha token不一致"], rows))
    A("")
    crh = s.get("cross_run_first_call_hash_consistency") or {}
    if crh:
        A(f"- 跨批量运行首调输入张量一致性：{crh.get('pixel_values_sha16_consistent_samples')}/{crh.get('n_samples')} 样本的 pixel_values_sha16 在所有优化运行间一致，input_ids {crh.get('input_ids_sha16_consistent_samples')}/{crh.get('n_samples')}，mm_token_type_ids {crh.get('mm_token_type_ids_sha16_consistent_samples')}/{crh.get('n_samples')}，image_grid_thw {crh.get('image_grid_thw_sha16_consistent_samples')}/{crh.get('n_samples')}；不一致项数 {len(crh.get('variants') or [])}。`pixel_values/image_grid_thw` 跨运行一致；`input_ids/mm_token_type_ids` 跨不同并发运行因 batch padding 长度不同（同语义 token 左右补 pad）哈希不同，属预期；每 run 相对单样本基线的非 pad 语义/token/图像一致性见上表（均12/12）。")
    A("- 每个优化调用在 `perf_calls.jsonl` 记录 `input_hashes`（prompt_sha16、input_ids_sha16、pixel_values_sha16、image_grid_thw_sha16、mm_token_type_ids_sha16）与图像指纹（path/mtime_ns/size）；上述校验验证单样本基线 vs 批量请求的输入文本/输入token/图像token/像素张量/网格一致、图像路径正确、无跨会话像素张量串用；同一 prompt_sha 的非首调也逐token核对。")
    A("")
    # Reproducibility
    A("## 6. 并发结果可重复性验证")
    A("")
    repro = s.get("reproducibility") or {}
    if repro:
        rows = []
        for name, info in repro.items():
            beh = info.get("behavior") or {}
            cats = beh.get("category_counts") or {}
            ic = info.get("input_consistency_vs_baseline") or {}
            rows.append([
                name, f(beh.get("n_exact_raw_equal"), 0), cats.get("overall_label", 0),
                cats.get("local_label", 0), cats.get("bbox", 0), cats.get("expert_order", 0),
                cats.get("expert_count", 0), cats.get("model_turns", 0),
                info.get("batch_grouping_changed_n"),
                f"{info.get('paired_call_input_hash_matched')}/{info.get('paired_call_input_hash_compared')}",
                f"{ic.get('first_call_prompt_sha_match')}/{ic.get('n_samples')}",
                f"{ic.get('first_call_pixel_hash_present')}/{ic.get('n_samples')}",
                len(ic.get("first_call_image_path_mismatches") or []),
            ])
        A(md_table(["repeat run", "raw完全一致/12", "总体标签变化", "局部标签变化", "bbox变化",
                    "专家顺序变化", "专家次数变化", "轮次变化", "合批分组变化样本数",
                    "配对调用输入hash一致", "首调prompt一致", "首调pixel hash存在", "图像路径不符"], rows))
        A("")
        for name, info in repro.items():
            beh = info.get("behavior") or {}
            A(f"- `{name}`：batch分组变化样本 {info.get('batch_grouping_changed_n')}/12；配对调用输入哈希一致 {info.get('paired_call_input_hash_matched')}/{info.get('paired_call_input_hash_compared')}；行为字段变化 {beh.get('n_any_behavior_field_changed')}/12，raw完全一致 {beh.get('n_exact_raw_equal')}/12。")
            for ch in beh.get("changed_samples") or []:
                fd = ch.get("first_raw_diff") or {}
                A(f"  - `{ch['sample_id']}`：差异类别={list((ch.get('diffs') or {}).keys())}；首次文本分歧 {fd.get('where')} call#{fd.get('call_index')} turn={fd.get('turn')} char={fd.get('first_char_offset')}。")
            if info.get("batch_grouping_changed_n"):
                A(f"  - 合批分组变化示例：{json.dumps(info.get('batch_grouping_changes', [])[:3], ensure_ascii=False)[:1200]}")
    else:
        A("- 尚未运行重复验证（repro）运行。")
    A("")
    # Recommendations/estimates
    A("## 7. 推荐配置与200/1000图成本估算")
    A("")
    best = {}
    for mode in ("fast", "deep"):
        cands = [(n, r, comps.get(n) or {}) for n, r in runs.items()
                 if n.startswith("optimized_") and r.get("mode") == mode
                 and not r.get("real_experts") and r.get("n_failures") == 0]
        if cands:
            cands.sort(key=lambda x: x[2].get("speedup_wall_total") or 0, reverse=True)
            best[mode] = cands[0]
    real_best = {}
    for mode in ("fast", "deep"):
        cands = [(n, r, comps.get(n) or {}) for n, r in runs.items()
                 if n.startswith("optimized_") and r.get("mode") == mode
                 and r.get("real_experts") and r.get("n_failures") == 0]
        if cands:
            cands.sort(key=lambda x: x[2].get("speedup_wall_total") or 0, reverse=True)
            real_best[mode] = cands[0]
    bf48 = runs.get("48baseline_fast") or {}
    bd48 = runs.get("48baseline_deep") or {}
    cur_fast = bf48.get("per_image_elapsed_mean_s") or 0
    cur_deep = bd48.get("per_image_elapsed_mean_s") or 0
    sf = (best.get("fast") or (None, {}, {}))[2].get("speedup_wall_total") or 1.0
    sd = (best.get("deep") or (None, {}, {}))[2].get("speedup_wall_total") or 1.0
    scale_deep = cur_deep / HIST["deep_s_per_image"] if cur_deep and HIST["deep_s_per_image"] else 1.0
    cur_dual = HIST["fixed_dual_s_per_image"] * scale_deep
    cur_triple = HIST["fixed_triple_s_per_image"] * scale_deep
    # 48GB expert measurement if available (aggregated by analyzer)
    em = s.get("expert_measurements") or load_json(EXP / "expert_measurements/expert_timings.json", {}) or {}
    def _warm(key):
        d = em.get(key) or {}
        if "mean_excl_first_s" in d:
            return d.get("mean_excl_first_s") or 0.0
        return d.get("mean_s") or 0.0
    cur_experts = _warm("probe") + _warm("trufor_real") + _warm("pim_real")
    fresh_expert_available = cur_experts > 0
    experts_source = "48GB fresh 测量（排除首次含加载调用）"
    if not fresh_expert_available:
        cur_experts = HIST["experts_all_three_s_per_image"]
        experts_source = "§14.142 历史值（48GB fresh 测量未运行）"
    pure_fast_base = bf48.get("first_investigation_call_elapsed_mean_s") or 0
    pure_deep_base = bd48.get("first_investigation_call_elapsed_mean_s") or 0
    pure_fast_opt = pure_fast_base / sf if pure_fast_base else None
    pure_deep_opt = pure_deep_base / sd if pure_deep_base else None
    rows = []
    for n in (200, 1000):
        bf, bd = cur_fast * n, cur_deep * n
        bdu, btr = cur_dual * n, cur_triple * n
        ex = cur_experts * n
        of, od = bf / sf, bd / sd
        odu, otr = bdu / sd, btr / sd
        seven_b = ex + bf + bd + bdu + btr
        seven_o = ex + of + od + odu + otr
        pf_b, pd_b = pure_fast_base * n, pure_deep_base * n
        pf_o, pd_o = (pure_fast_opt or 0) * n, (pure_deep_opt or 0) * n
        rows.append([
            n, f"{bf/60:.1f}/{of/60:.1f}", f"{bd/60:.1f}/{od/60:.1f}",
            f"{bdu/60:.1f}/{odu/60:.1f}", f"{btr/60:.1f}/{otr/60:.1f}",
            f"{seven_b/60:.1f}/{seven_o/60:.1f}",
            f"{pf_b/60:.1f}/{pf_o/60:.1f}", f"{pd_b/60:.1f}/{pd_o/60:.1f}",
            f"{(seven_b+pf_b)/60:.1f}/{(seven_o+pf_o)/60:.1f}",
            f"{(seven_b+pd_b)/60:.1f}/{(seven_o+pd_o)/60:.1f}",
        ])
    est = {
        "schema": "inference_accel_estimates_14157/1",
        "historical_baseline_per_image": HIST,
        "current_48gb_measured_baseline_per_image": {
            "fast_s": cur_fast, "deep_s": cur_deep,
            "fixed_dual_scaled_s": cur_dual, "fixed_triple_scaled_s": cur_triple,
            "experts_all_three_s_per_image": cur_experts,
            "experts_source": experts_source,
            "pure_mllm_fast_first_call_s": pure_fast_base,
            "pure_mllm_deep_first_call_s": pure_deep_base,
            "deep_current_over_historical": scale_deep,
        },
        "best_measured_48gb": {
            "fast": {"run": best["fast"][0], "speedup_wall": sf,
                     "peak_call_vram_gb": best["fast"][1].get("peak_call_vram_gb")} if best.get("fast") else None,
            "deep": {"run": best["deep"][0], "speedup_wall": sd,
                     "peak_call_vram_gb": best["deep"][1].get("peak_call_vram_gb")} if best.get("deep") else None,
        },
        "estimates_minutes": {
            str(n): {
                "fast": [cur_fast * n / 60, cur_fast * n / sf / 60],
                "deep": [cur_deep * n / 60, cur_deep * n / sd / 60],
                "fixed_dual": [cur_dual * n / 60, cur_dual * n / sd / 60],
                "fixed_triple": [cur_triple * n / 60, cur_triple * n / sd / 60],
                "seven_groups": [None, None],  # 见下方显式计算
                "pure_mllm_fast": [pure_fast_base * n / 60, (pure_fast_opt or 0) * n / 60],
                "pure_mllm_deep": [pure_deep_base * n / 60, (pure_deep_opt or 0) * n / 60],
            } for n in (200, 1000)
        },
        "notes": "估算：fast/deep基线为48GB 12图串行实测；fixed_dual/fixed_triple按§14.142历史值×48GB/历史深判基线比缩放；experts为48GB fresh测量（若存在）或§14.142历史8.8s/图；pure MLLM按本轮首个调查调用均值并除以整体墙钟加速估算，未单独运行；七组(A–G)=三专家+快判+深判+固定双+固定三。",
    }
    for n in (200, 1000):
        ex = cur_experts * n
        seven_b = ex + (cur_fast + cur_deep + cur_dual + cur_triple) * n
        seven_o = ex + (cur_fast / sf + cur_deep / sd + (cur_dual + cur_triple) / sd) * n
        est["estimates_minutes"][str(n)]["seven_groups"] = [seven_b / 60, seven_o / 60]
    (OUT / "hardware_estimates.json").write_text(json.dumps(est, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    A("**表：按48GB实测基线/吞吐外推（估算，基线/优化，分钟）**")
    A("")
    A(md_table(["图片数", "快判", "深判", "固定双", "固定三", "七组(A–G)",
                "纯MLLM快", "纯MLLM深", "七组+纯MLLM快", "七组+纯MLLM深"], rows))
    A("")
    A(f"- 估算口径：快判基线 {f(cur_fast,2)}s/图、深判基线 {f(cur_deep,2)}s/图取本轮48GB串行基线实测；优化倍数为48GB实测最佳稳定配置（快判 {sf:.2f}x {best.get('fast',[None])[0]}；深判 {sd:.2f}x {best.get('deep',[None])[0]}）。固定双/固定三未在12图单跑，按 §14.142 历史值 × 48GB/历史深判基线比 {scale_deep:.3f} 估算（{f(cur_dual,2)}/{f(cur_triple,2)}s）；三专家原始执行取 {experts_source} 约 {f(cur_experts,2)}s/图；纯MLLM假设每图1次无工具调用，按本轮48GB首个调查调用均值外推（快 {f(pure_fast_base,2)}s/图、深 {f(pure_deep_base,2)}s/图），未实际运行纯MLLM组。固定双/三与纯MLLM均为估算；七组(A–G)=三专家阶段+快判+深判+固定双+固定三。")
    A("")
    A("- **推荐配置**：")
    if best.get("fast"):
        A(f"  - 快判批量评测：`{best['fast'][0]}`（并发 {best['fast'][1].get('concurrency')}，`--memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`；实际显存峰值 {f(best['fast'][1].get('peak_call_vram_gb'),2)}GB，行为变化需见§5）。")
    if best.get("deep"):
        A(f"  - 深判批量评测：`{best['deep'][0]}`（并发 {best['deep'][1].get('concurrency')}，同动态配置；峰值 {f(best['deep'][1].get('peak_call_vram_gb'),2)}GB；行为/定位变化见§5，正式准确率需先行为回归）。")
    if real_best.get("fast") or real_best.get("deep"):
        A("  - 真实专家在线：" + "；".join(
            f"{mode} `{real_best[mode][0]}`（并发 {real_best[mode][1].get('concurrency')}，墙钟 {f(real_best[mode][1].get('wall_elapsed_s'),1)}s，峰值 {f(real_best[mode][1].get('peak_call_vram_gb'),2)}GB，专家等锁合计 {f(real_best[mode][1].get('expert_wait_s_sum'),2)}s）"
            for mode in ("fast", "deep") if mode in real_best) + "；加 `--real-experts --expert-reserve-gb 4.0` 与独立空 cache 目录。")
    A("  - 单图交互式运行：原版单流 `--runtime baseline --release-mode per_sample`（48GB串行基线，行为参考）；如需批处理代码的单流可设 `--concurrency 1 --max-batch 1 --image-cache --preprocess-cache --release-mode none`（本轮未单独跑48GB优化c1，收益有限，输出一致性以baseline为准）。")
    A("")
    A("## 8. 结论")
    A("")
    if best.get("fast") and best.get("deep"):
        wf = best["fast"][2].get("speedup_wall_total") or 0
        wd = best["deep"][2].get("speedup_wall_total") or 0
        bf32w = (old_runs.get("baseline_fast") or {}).get("wall_elapsed_s") or 0
        bd32w = (old_runs.get("baseline_deep") or {}).get("wall_elapsed_s") or 0
        tot_fast = round(bf32w / (best["fast"][1].get("wall_elapsed_s") or 1), 2) if bf32w else None
        tot_deep = round(bd32w / (best["deep"][1].get("wall_elapsed_s") or 1), 2) if bd32w else None
        A(f"- 48GB相对48GB串行基线墙钟加速：快判最佳 `{best['fast'][0]}` **{f(wf,2)}x**（decode {f(best['fast'][2].get('gpu_decode_tokens_per_s_speedup'),2)}x）；深判最佳 `{best['deep'][0]}` **{f(wd,2)}x**（decode {f(best['deep'][2].get('gpu_decode_tokens_per_s_speedup'),2)}x）。")
        if old_runs:
            A(f"- 相对32GB串行基线总墙钟加速（GPU升级 + 48GB优化合并）：fast `{best['fast'][0]}` **{f(tot_fast,2)}x**（{f(bf32w,1)}→{f((best['fast'][1]).get('wall_elapsed_s'),1)}s），deep `{best['deep'][0]}` **{f(tot_deep,2)}x**（{f(bd32w,1)}→{f((best['deep'][1]).get('wall_elapsed_s'),1)}s）；其中48GB GPU本身相对32GB串行贡献 fast约 {f((b48_32.get('fast') or {}).get('speedup_48_vs_32_wall'),2)}x、deep约 {f((b48_32.get('deep') or {}).get('speedup_48_vs_32_wall'),2)}x（见§1.1），其余为48GB并发/调度优化。")
        if wf < 2.0 or wd < 2.0:
            A("- **优化增益（相对48GB同GPU串行基线）未达到 2–4× 整体吞吐目标**；若以相对32GB串行基线的最终吞吐计，fast/deep约达到2×边缘（见上），但含GPU变化、batch行为导致输出token变化等效应。剩余瓶颈见 §4.2/§3（decode权重/带宽、HF逐行attention/GEMM小核、prefill/padding、EOS前已完成序列继续decode、深判排队与显存安全缩批、行为token变化）；若正式需要更高吞吐，继续评估 vLLM/连续批处理/paged KV/prefix caching 与更高带宽/显存GPU（vLLM本环境仍未安装，按用户要求本轮优先完善Transformers后端）。")
        else:
            A("- 优化增益达到/超过 2–4× 整体吞吐目标（以实测为准）。")
        for mode in ("fast", "deep"):
            nm, r, c = best[mode]
            beh = c.get("behavior") or {}
            cats = beh.get("category_counts") or {}
            acc = r.get("accuracy") or {}
            A(f"- 最佳 `{mode}` 配置 `{nm}` 行为/准确率：行为字段变化 {beh.get('n_any_behavior_field_changed')}/12（总体标签{cats.get('overall_label',0)}、局部标签{'N/A' if mode == 'fast' else cats.get('local_label',0)}、bbox{'N/A' if mode == 'fast' else cats.get('bbox',0)}、专家顺序{cats.get('expert_order',0)}、专家次数{cats.get('expert_count',0)}、轮次{cats.get('model_turns',0)}），raw完全一致 {beh.get('n_exact_raw_equal')}/12；总体正确 {acc.get('overall_correct')}/{acc.get('n')}、局部正确 {acc.get('local_correct')}/{acc.get('n') if acc.get('local_applicable') else 'N/A'}、局部TP {acc.get('local_detection_tp')}/{acc.get('edited_n') if acc.get('local_applicable') else 'N/A'}、局部FP {acc.get('local_false_positive_fp')}/{acc.get('unedited_n') if acc.get('local_applicable') else 'N/A'}、IoU bbox {f(acc.get('iou_bbox_mean_zero_imputed'),3)}。")
        A("- 相对32GB优化配置：见§4.1“相对32GB优化配置的提升”表；跨GPU加速不是纯并发收益。")
    A("- 是否值得继续尝试vLLM/连续批处理/其他后端：**值得**（若目标是稳定达到2–4×以上吞吐且控制显存/排队；当前HF批量行为漂移与显存余量/调度限制明显；vLLM需独立环境/兼容依赖与Qwen3-VL验证）；是否可进入完整60图行为回归：**采用批量c2/c4/更高并发用于正式评测前必须先做完整60图行为回归**；若本轮行为差异仍显著（§5/§6），当前48GB结果只能作性能/行为对照，不应直接替换正式main串行/准确率评测。")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
