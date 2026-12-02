"""
g8 的批次生成入口（阶段 4.5）。

为什么不是 `generate_trajectories_g4.py`：那是 **G4 多策略矩阵**的入口——策略表是
旧工具箱（noise/jpeg/freq/probe）、客户端是 Qwen2.5、还要过 applicability 门禁。
拿它跑 g8，等于"验收看的管线"和"生成数据的管线"不是同一条。所以小批用自己的入口，
而且**与验收入口同源**：会话由 `main.build_pipeline("qwen")` 构造（CUDA 门禁、专家
不可用即拒、设备自动解析并打印），不是另写一份等价物。

用法：
  # 0) 先建变体（8 源 × 4 格式，类平衡，固定 seed；CPU）
  python scripts/build_variants_g4.py --generation g8 --batch b1 --sources 8

  # 1) CPU 干跑（mock 客户端与专家，验证管道与落盘）
  python scripts/g8_generate_batch.py --generation g8 --batch b1 --dry-run --limit 2

  # 2) 真实会话（需授权；与验收入口同一条管线）
  FORENSIC_ALLOW_GPU=1 PROBE_WEIGHTS=<probe.pth> \\
    python scripts/g8_generate_batch.py --generation g8 --batch b1 --local-files-only --greedy

产物：
  * 记录（每条会话一个）：`sft_data/<gen>/trajectories/<batch>/<variant_id>.json`
  * 会话 trace：`SessionLogger` 默认目录（`traces/sft_sessions/`），记录里写 `trace_path`
  * 批次身份：`sft_data/<gen>/trajectories/<batch>/metadata.json`

外部 Agent（`--purpose external_evaluation_only`）在加载模型前后各有一道门
（plan §4.12b）：逐样本验收 + 现场指纹 + 验收协议身份。任何一道失败都不创建
批次目录、不写记录/trace/metadata。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import HALTING_POLICY, PROJECT_ROOT  # noqa: E402
from utils.batch import (assert_not_frozen_batch, assert_protocol_accepted,
                         batch_paths)  # noqa: E402

# 与验收一致的默认：贪心、非思考、固定 revision（客户端自己保证）
DEFAULT_MODE = "non-thinking"
#: 证据如何进入模型输入。身份记录与实际构造必须读同一个常量，否则身份会撒谎。
EVIDENCE_INJECTION = "text+image"
# 记录 schema 标着这一批是 g8 主线口径（转换门禁按它决定要不要证据检查字段）
RECORD_SCHEMA = "g8_r1"


def load_manifest(path: str) -> Dict[str, dict]:
    with open(path, encoding="utf-8") as handle:
        report = json.load(handle)
    # 两种清单：项目内变体（`variants`，键是相对路径）与外部评测输入
    # （`inputs`，条目自带 path）。后者也要能直接喂给批次入口，否则外部 Agent
    # 评测就得再写一份等价物——两条路径分叉，"同一条管线"的说法就不成立了。
    entries = report.get("variants")
    if entries is None:
        entries = report.get("inputs")
    if entries is None:
        raise SystemExit(f"无法识别的清单（既没有 variants 也没有 inputs）：{path}")
    if isinstance(entries, list):
        return {entry["path"]: {**entry, "path": entry["path"]} for entry in entries}
    return {path_key: {**entry, "path": entry.get("path") or path_key}
            for path_key, entry in entries.items()}


def _record(variant: dict, policy_name: str, tools_served: List[str],
            result: dict, trace_path: str, elapsed: float,
            policy_version: str, schema: str) -> dict:
    """
    一条会话 → 一条记录。

    字段照 g7 的记录契约（转换器与审核都按它读），不另立一套：少一个字段，
    下游就会静默少一段（`evidence_check` 缺失会让转换门禁把整条判为旧 schema）。
    """
    verdict = result["final_verdict"]
    metadata = (result.get("trace_metadata") or {})
    return {
        "record_schema": schema,
        "trajectory_id": f"{policy_name}__{variant['variant_id']}",
        "policy": policy_name,
        "policy_version": policy_version,
        "tools_served": list(tools_served),
        "variant_id": variant["variant_id"],
        "source_id": variant["source_id"],
        "split": variant["split"],
        "generator": variant["generator"],
        "treatment": variant["treatment"],
        "container": variant["container"],
        "ground_truth": variant["label"],
        "model_candidate": verdict.get("model_candidate"),
        "final_verdict": verdict.get("verdict"),
        "verdict_status": verdict.get("verdict_status"),
        **({"certainty": verdict.get("certainty"),
            "verdict_schema": verdict.get("verdict_schema")}
           if "certainty" in verdict else {}),
        **({"confidence": verdict.get("confidence")}
           if "confidence" in verdict else {}),
        "report": verdict.get("report"),
        "policy_reasons": verdict.get("policy_reasons"),
        "reference": verdict.get("reference"),
        "posterior": verdict.get("posterior"),
        "conflict_score": verdict.get("conflict_score"),
        "halting_reason": result.get("halting_reason"),
        "conclusion": verdict.get("conclusion"),
        "evidence_check": verdict.get("evidence_check"),
        "evidence": result.get("evidence_chain") or [],
        # 计数器在 trace 的 metadata 里是**平铺**的几个字段（没有嵌套的 counters），
        # 记录里按旧契约合成一份：审核与统计都按这几个名字读。
        "counters": metadata.get("counters") or {
            "model_turns": metadata.get("model_turn_count"),
            "expert_calls": metadata.get("expert_call_count"),
            "unique_evidence": metadata.get("unique_evidence_count"),
            "suppressed_duplicates": metadata.get("suppressed_duplicate_count"),
            "weighted_cost": metadata.get("weighted_cost"),
        },
        "scores": result.get("scores") or {},
        "elapsed_s": round(elapsed, 1),
        "image_path": os.path.relpath(result["image_path"], PROJECT_ROOT)
        if result.get("image_path") else None,
        "trace_path": os.path.relpath(trace_path, PROJECT_ROOT),
    }


def _file_sha256(path: str) -> str:
    import hashlib

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_variants_identical(manifest_path: str, source_manifest_path: str) -> None:
    """
    开跑前逐文件核对：本批的**输入文件**必须与对照批逐字节相同。

    "同一个 seed 重建一遍"只是在假定编码器确定性；名字相同、来源相同、字节不同，
    仍然会让对照不成立，而记录里看不出来。所以这里直接比真实文件的 sha256。

    路径由调用方给出（而不是在这里拼 `batch_paths`）：测试因此只需要临时目录，
    **任何测试都不写进仓库的批次目录**——之前那版就是在这里拼仓库路径，跑测试时
    在 `sft_data/g8/variants/` 下留了两个夹具目录。
    """
    current = load_manifest(manifest_path)
    source_path = source_manifest_path
    if not os.path.exists(source_path):
        raise SystemExit(f"对照批的变体清单不存在：{source_path}")
    source = {entry["variant_id"]: entry for entry in load_manifest(source_path).values()}
    problems = []
    for entry in current.values():
        variant_id = entry["variant_id"]
        other = source.get(variant_id)
        if other is None:
            problems.append(f"{variant_id}: 对照批里没有这个变体")
            continue
        ours = os.path.join(PROJECT_ROOT, entry["path"])
        theirs = os.path.join(PROJECT_ROOT, other["path"])
        if not (os.path.exists(ours) and os.path.exists(theirs)):
            problems.append(f"{variant_id}: 文件缺失")
            continue
        if _file_sha256(ours) != _file_sha256(theirs):
            problems.append(f"{variant_id}: 字节不同")
    extra = set(source) - {entry["variant_id"] for entry in current.values()}
    problems.extend(f"{name}: 对照批有、本批没有" for name in sorted(extra))
    if problems:
        raise SystemExit("与对照批逐文件核对失败（拒绝启动）：\n  " + "\n  ".join(problems))
    print(f"逐文件核对通过：{len(current)} 个输入文件与对照批的 sha256 全部相同"
          f"（{os.path.dirname(source_manifest_path)}）")


def run_batch(generation: str, batch: str, manifest_path: str,
              tools_policy: str, limit: Optional[int], dry_run: bool,
              allow_frozen: bool, greedy: bool, inference_mode: str,
              local_files_only: bool, out_dir: Optional[str] = None,
              assert_identical_to: Optional[str] = None,
              purpose: str = "unspecified",
              protocol_batch: Optional[str] = None,
              protocol_generation: Optional[str] = None,
              protocol_paths: Optional[dict] = None) -> dict:
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    assert_not_frozen_batch(batch, "生成新轨迹", generation, allow=allow_frozen)
    # 协议批次与本次运行的代次是**两件事**：外部评测将来可能在新代次目录下跑，
    # 而验收身份始终绑定 g8/b2。默认相同，但允许显式指定，不能靠名字猜。
    protocol_generation = protocol_generation or generation
    accepted_protocol = None
    if purpose == "external_evaluation_only":
        # 第一阶段门禁（plan §4.12b）：冻结 + 逐样本覆盖 + 现场指纹 + 验收身份
        # 已登记。全部在创建批次目录、加载模型**之前**完成——失败不留产物。
        accepted_protocol = assert_protocol_accepted(
            protocol_generation, protocol_batch or "b2", purpose,
            **(protocol_paths or {}))
    paths = batch_paths(batch, generation)
    if out_dir is None:
        if dry_run:
            # 干跑**不写批次目录**：mock 会话与真实会话在记录里长得一样，混进去就是
            # "假数据当真的收"（转换器不会、也无法分辨）。记录**与 trace 都**放到
            # dry_run 目录——只隔离记录、把 mock 的 trace 留在批次目录里，
            # 就是让审阅者在批次材料里翻到一份假会话（实测发生过：6 个干跑 trace）。
            out_dir = os.path.join(PROJECT_ROOT, "traces", "dry_run_records",
                                   generation, batch)
        else:
            out_dir = paths["trajectories"]
    # 真实批次的 trace 落在 `traces/sft_sessions/<代次>/<批次>/`（与旧约定同一棵树）；
    # 干跑与显式 out_dir（测试）都跟着记录走，两样东西永远同进同出。
    default_traces = (not dry_run and out_dir == paths["trajectories"])
    trace_dir = (os.path.join(PROJECT_ROOT, "traces", "sft_sessions", generation, batch)
                 if default_traces else os.path.join(out_dir, "sessions"))
    # **不在这里建目录**：第二阶段协议身份比对（需要真实管线对象）通过后才建，
    # 否则门禁失败会留下一个看起来像正常结果的空批次目录。

    if assert_identical_to:
        assert_variants_identical(
            manifest_path,
            batch_paths(assert_identical_to, generation)["variants"])

    variants = load_manifest(manifest_path)
    if limit:
        variants = dict(list(variants.items())[:limit])

    # 客户端与专家由与验收**同一条入口**构造（CUDA 门禁、专家不可用即拒、设备
    # 自动解析都在里面）。客户端只建一次（一次加载 17.5 GB），**每条会话新建
    # 状态机**：一条会话的证据链、计数器与会话文本不该漏到下一条。
    import main as entry

    mllm_type = "mock" if dry_run else "qwen"
    # g8 历史评测/回放是 PROBE+NPR+UnivFD 口径；默认工具池已改为
    # PROBE+TruFor+PIM，这里必须显式请求旧三专家，不能跟随新默认。
    base = entry.build_pipeline(
        mllm_type, greedy=greedy,
        inference_mode=inference_mode,
        local_files_only=local_files_only,
        tools=ForensicStateMachine.HISTORICAL_TOOL_TAGS)
    client, experts = base._mllm, base._experts
    tools_served = sorted(experts)

    actual_protocol = None
    if purpose == "external_evaluation_only":
        # 第二阶段门禁：用**构建出来的真实对象**生成身份，与验收身份逐字段比较。
        # 不读命令行声明，也不读 b2 的元数据——那两者都可能与实际的管线不一致。
        from utils.protocol_identity import (accepted_path as default_accepted_path,
                                             assert_compatible, runtime_identity)

        actual_protocol = runtime_identity(
            base, tools_policy=tools_policy, greedy=greedy,
            inference_mode=inference_mode,
            evidence_injection=EVIDENCE_INJECTION)
        assert_compatible(
            accepted_protocol, actual_protocol,
            generation=protocol_generation, batch=protocol_batch or "b2",
            accepted_path=(protocol_paths or {}).get("accepted_path")
            or default_accepted_path(protocol_generation, protocol_batch or "b2"))

    # 两道门都通过后才允许出现批次产物（记录 / trace / metadata）。
    os.makedirs(out_dir, exist_ok=True)

    code_identity = _code_identity()          # 开跑前取，避免把本批次输出算进 dirty
    records, skipped = [], 0
    started = time.time()
    for key, variant in variants.items():
        record_path = os.path.join(out_dir, f"{variant['variant_id']}__{tools_policy}.json")
        if os.path.exists(record_path):
            skipped += 1
            continue
        image_path = os.path.join(PROJECT_ROOT, variant["path"])
        # 每条会话一个 trace 文件，与记录一一对应（审核页要能点回原始对话）。
        logger = SessionLogger(sft_dir=trace_dir)
        if callable(getattr(client, "reset", None)):
            client.reset()
        fsm = ForensicStateMachine(
            client, experts, logger=logger,
            evidence_injection=EVIDENCE_INJECTION,
            # 变体自己知道它属于哪个格式格：校准权重因此取该格的测量。
            condition=variant["treatment"])
        t0 = time.perf_counter()
        result = fsm.run(image_path, ground_truth=variant["label"])
        elapsed = time.perf_counter() - t0
        trace_path = result["sft_data_path"]
        with open(trace_path, encoding="utf-8") as handle:
            trace = json.load(handle)
        result["trace_metadata"] = trace.get("metadata") or {}
        result["image_path"] = image_path
        record = _record(variant, tools_policy, tools_served, result, trace_path,
                         elapsed, HALTING_POLICY, RECORD_SCHEMA)
        with open(record_path, "w", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
        records.append(record)
        mark = "" if dry_run else f"  VRAM {_vram_gb():.2f} GB"
        print(f"  [{len(records)}] {variant['variant_id']} "
              f"{variant['treatment']:10s} {elapsed:6.1f}s"
              f"  {record['final_verdict']}/{variant['label']}"
              f"  {record['verdict_status']}{mark}", flush=True)

    metadata = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "generation": generation,
        "batch": batch,
        "mode": "dry_run" if dry_run else "gpu",
        "policy": tools_policy,
        "policy_version": HALTING_POLICY,
        "tools_served": tools_served,
        "evidence_injection": EVIDENCE_INJECTION,
        "decoding": {"greedy": greedy, "inference_mode": inference_mode},
        "variants_total": len(load_manifest(manifest_path)),
        "variants_this_run": len(variants),
        "sessions_written": len(records),
        "sessions_skipped_existing": skipped,
        "elapsed_s": round(time.time() - started, 1),
        "model": _model_identity(base),
        "experts": _expert_identity(base),
        "prompts": _prompt_identity(),
        "code": code_identity,
        "budget": _budget_identity(),
        "purpose": purpose,
        "entry": "scripts/g8_generate_batch.py → main.build_pipeline",
        "manifest": os.path.relpath(manifest_path, PROJECT_ROOT),
    }
    if actual_protocol is not None:
        from utils.protocol_identity import identity_sha256

        accepted_file = ((protocol_paths or {}).get("accepted_path")
                         or os.path.join(PROJECT_ROOT, "sft_data",
                                         protocol_generation, "review",
                                         protocol_batch or "b2",
                                         "accepted_protocol.json"))
        metadata["protocol"] = {
            "accepted_file": os.path.relpath(accepted_file, PROJECT_ROOT),
            "accepted_identity_sha256": (
                accepted_protocol.get("identity_sha256")
                or identity_sha256(accepted_protocol.get("identity") or {})),
            "actual_identity_sha256": identity_sha256(actual_protocol),
            "compared": True,
        }
    with open(os.path.join(out_dir, "metadata.json"), "w", encoding="utf-8") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2)
    print(f"\n记录 {len(records)} 条（跳过已存在 {skipped} 条）→ {out_dir}")
    return metadata


def _vram_gb() -> float:
    try:
        import torch

        return torch.cuda.max_memory_allocated() / 1024 ** 3
    except Exception:
        return 0.0


def _model_identity(fsm) -> dict:
    """主模型身份：与验收登记使用同一个采集函数（utils/protocol_identity）。"""
    from utils.protocol_identity import model_identity

    return model_identity(getattr(fsm, "_mllm", None))


def _expert_identity(fsm) -> Dict[str, dict]:
    """专家身份：同一个采集函数，保证批次元数据与验收身份可逐字段对上。"""
    from utils.protocol_identity import expert_identity

    return expert_identity(fsm._experts or {})


def _prompt_identity() -> dict:
    from utils.protocol_identity import prompt_identity

    return prompt_identity()


def _budget_identity() -> dict:
    from utils.protocol_identity import budget_identity

    return budget_identity()


def _code_identity() -> dict:
    """
    实际跑的代码身份：commit + 是否 dirty。

    "固定 revision/权重/参数"若只有模型与专家的身份，代码本身仍可能在某次提交间
    被改过——批次记录必须能回答"这批数据是哪份代码跑出来的"。
    """
    import subprocess

    def _git(*args) -> str:
        try:
            return subprocess.run(["git", *args], cwd=PROJECT_ROOT, capture_output=True,
                                  text=True, timeout=30).stdout.strip()
        except Exception:
            return ""

    commit = _git("rev-parse", "HEAD")
    # `dirty` 只回答"**代码**与提交是否不同"：只看已跟踪文件的修改。
    # 批次自己的输出（records/traces）是未跟踪产物，不该让"代码身份"变脏——
    # b2 的第一次记录就把自己的输出算进了 dirty_paths，属工具口径错误。
    tracked = _git("status", "--porcelain", "--untracked-files=no")
    untracked = _git("status", "--porcelain", "--untracked-files=normal")
    return {"commit": commit or "未记录",
            "dirty": bool(tracked),
            "dirty_paths": [line[3:] for line in tracked.splitlines()][:20] if tracked else [],
            "untracked_files": sum(1 for line in untracked.splitlines()
                                   if line.startswith("??")),
            "branch": _git("rev-parse", "--abbrev-ref", "HEAD") or "未记录"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--generation", required=True)
    parser.add_argument("--batch", required=True)
    parser.add_argument("--manifest", default=None,
                        help="变体清单（默认 sft_data/<gen>/variants/<batch>/manifest.json）")
    parser.add_argument("--policy", default="g8_default",
                        help="记录里的策略名（g8 只有一条：新工具箱）")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true",
                        help="mock 客户端与 mock 专家（CPU 管道验证，不加载权重）")
    parser.add_argument("--allow-frozen", action="store_true")
    parser.add_argument("--greedy", action="store_true", default=True)
    parser.add_argument("--inference-mode", default=DEFAULT_MODE,
                        choices=("thinking", "non-thinking"))
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument("--assert-variants-identical-to", default=None,
                        help="开跑前逐文件核对本批输入与对照批（如 b1）的 sha256 完全相同")
    parser.add_argument("--protocol-generation", default=None,
                        help="验收协议批次所属代次（默认与 --generation 相同）；"
                             "外部评测通常绑定 g8/b2")
    parser.add_argument("--purpose", default="unspecified",
                        help="批次用途，写进 metadata：例如 protocol_acceptance_only / "
                             "external_evaluation_only（两者都不产生可训练 SFT 数据）")
    parser.add_argument("--protocol-batch", default=None,
                        help="external_evaluation_only 的前置批次（默认 b2）："
                             "它必须已冻结、逐样本验收全部通过，并在 "
                             "review/<批次>/accepted_protocol.json 登记了协议身份，"
                             "否则拒绝启动")
    args = parser.parse_args()

    if not args.dry_run and os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        print("真实批次需要授权：确认后加 FORENSIC_ALLOW_GPU=1 重跑"
              "（或先用 --dry-run 在 CPU 上验证管道）", file=sys.stderr)
        return 2
    if args.local_files_only:
        os.environ["HF_HUB_OFFLINE"] = "1"

    paths = batch_paths(args.batch, args.generation)
    manifest = args.manifest or paths["variants"]
    if not os.path.exists(manifest):
        print(f"变体清单不存在：{manifest}\n先跑：python scripts/build_variants_g4.py "
              f"--generation {args.generation} --batch {args.batch} --sources 8",
              file=sys.stderr)
        return 2

    metadata = run_batch(args.generation, args.batch, manifest, args.policy,
                         args.limit, args.dry_run, args.allow_frozen, args.greedy,
                         args.inference_mode, args.local_files_only,
                         assert_identical_to=args.assert_variants_identical_to,
                         purpose=args.purpose,
                         protocol_batch=args.protocol_batch,
                         protocol_generation=args.protocol_generation)
    print(f"model: {json.dumps(metadata['model'], ensure_ascii=False)[:160]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
