#!/usr/bin/env python3
"""Append §15.1 completion records to plan.md, claude_operation_log.md and
KNOWN_ISSUES.md from final inventory outputs (idempotent)."""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"


def main():
    ts = time.strftime("%Y-%m-%d %H:%M +0800")
    iso_ts = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    s = json.loads((OUT / "summary.json").read_text())
    h = s["headline"]
    cost = json.loads((OUT / "cost_estimates_500_5000.json").read_text())
    m = json.loads((OUT / "g_cost_baseline_measured.json").read_text())
    inv = json.loads((OUT / "inventory_raw.json").read_text())
    # ---------------- plan.md ----------------
    plan = ROOT / "plan.md"
    txt = plan.read_text()
    # update top status line
    txt = txt.replace("**状态**　§15.0 已确定研究范围，下一步为 §15.1 数据与接口盘点。尚未选样、训练或改动运行时代码。",
                      "**状态**　§15.1 数据与接口盘点已完成（2027-01-02）；下一步等待审核后进入 §15.2 建立独立开发池。尚未选样、训练或改动运行时代码。")
    if "## §15.1 盘点完成记录" not in txt:
        add = f"""

## §15.1 盘点完成记录（{ts}，分支 `codex/final-decision-model`，基于 `origin/main` `8282b59e`，正式 Base `ff2f5370` 未改）

- **范围/边界**：只读盘点云端 `dataset/` 全部原始数据、历史集合、`benchmark2000_v1` formal+reserve 冻结清单与 provenance、G 组真实 trace/records、专家测量缓存与 G 运行成本；未正式选样、未运行 MLLM/专家、未训练、未改运行时/权重/阈值/提示词/冻结数据/历史产物；交付 `docs/development/PHASE15_DATA_INVENTORY.md`、`sft_data/phase15_data_inventory_20270102/` CSV/JSON、schema 与 5 个匿名示例、成本表与脚本；停止等待审核。
- **原始与隔离后数量**：原始 labeled 池 130,469 行（R30,352/G25,216/T70,781/E4,120；全局结构组件106,983；另 CORD 100 未标注观察）。精确重复 CRC32+size→SHA-256 复核得 {len(inv['duplicate_groups'])} 组/多出 {h['exact_duplicates_extra_rows_raw']} 行；发现跨数据集 Chameleon real↔GenImage Real 1000 对完全同图；WildRF 445 对、DocTamper 1,722 行重复、AIForge/AIGI/IMD/Synth 等内部重复；Columbia auth-tile 图得出 96 tile+180 splc 巨型同源组件。排除冻结 formal2000+reserve200 的整条来源组与精确重复后移除 {h['excluded_rows_in_frozen_components']} 行；剩余 **{h['remaining_rows']} 行**（R{h['remaining_label_counts'].get('R'):,}/G{h['remaining_label_counts'].get('G'):,}/T{h['remaining_label_counts'].get('T'):,}/E{h['remaining_label_counts'].get('E'):,}）→全局精确去重 **{h['remaining_rows_exact_unique_global']:,} 张**（R{h['remaining_rows_exact_unique_global_labels'].get('R'):,}/G{h['remaining_rows_exact_unique_global_labels'].get('G'):,}/T{h['remaining_rows_exact_unique_global_labels'].get('T'):,}/E{h['remaining_rows_exact_unique_global_labels'].get('E'):,}）→全局独立来源组件 **{h['remaining_source_components_global']:,} 组**。结构上界未做全池感知近重复穷举；113张快速试点0命中；`phase15_near_dup_audit.py` 留 §15.2 候选筛选。
- **重点发现**：Columbia 严格同源后仅余69张孤立 R、T=0；OpenForensics 冻结后 R=0/T=7,199（polygon非像素mask）；AIGI-Bench剩13（R12/G1）；Synthbuster剩R867/G7；FFHQ-FM GAN/Diffusion剩余1,620行（R875/T745，354身份跨子集共享并合并）；FakeFlickr剩余726源/7,260行（R1,452/G1,452/T1,452/E2,904，含规模化的唯一 E 来源但许可未核实）；AIForge剩余5,870行/2,904组（R2,935/T2,935，CC-BY-NC-SA）；AutoSplice 5,894行（R2,273/T3,621，2,273组，学术非商业）；Korus 132行/66组、COVERAGE 68行/34组；DocTamper 49,962行全T/48,243去重图/无R。E 剩余 2,968行仅 FakeFlickr+EditBench（790独立来源组）且许可未核实；许可分类：documented研究/非商业/学术 38,661行（38,608独立图）、component逐图审核618行、unverified 83,537行（81,398独立图）、MNW评测禁用1,100行、CORD无标注100。
- **接口/schema**：G formal 2000 label=null；调用 PROBE1984/TruFor1997/PIM389（总4370，2.185/样本）；completed1963/系统失败37（验证失败36+无法解析1）/主动弃权83；executed_order 与 evidence_audit measured 2000/2000一致、failures0。完成 `final_input_schema.json`（`phase15_final_input_v1`，仅白名单：测量状态/三专家原始字段与候选区域/跨专家空间关系/前级 verdict/local/reason/report/synthesis/可见决策笔记/证据ID；剔除数据集/路径/truth/sample_id/未调用缓存；系统失败v1不训练）与 `anonymized_input_examples.json`（5例覆盖真实、整图生成、局部篡改、主动弃权、系统失败，泄露扫描通过）。缓存复用条件：输入字节SHA、权重SHA（PROBE c8caa9ba…/TruFor ac1d90e3…/PIM ee57e86d…）、recipe/预处理/阈值/输出语义全部一致才可复用，且仅 B2 实际调用工具的结果可作末级输入；formal2000 缓存属冻结测试不可用于开发池，历史 eval260 260样本缓存未确认（上限节省≤0.074 GPU·h）；默认按冷启动估算。
- **成本（实测+外推，全部写清假设）**：G formal 2000：valid_rate98.15%、批wall合计{m['batch_wall_sum_h']}h、首末日历跨度{m['span_h']}h（停顿系数{m['pause_multiplier_span_over_batch_wall']}×）、有效吞吐{m['throughput_images_per_hour_batch_wall']}图/h、有效38.75s/尝试、峰值显存{m['gpu_peak_used_gib_max']}GiB/49,140MiB（余量~48MiB）；冷专家 A/B/C 实测 0.1744/0.8165/0.2162 s/张，按调用率加权1.0303s/尝试。500→5000有效轨迹：尝试510/1019/2038/3057/5095；冷启动合计 GPU·h 5.64/11.26/22.52/33.78/56.30（专家缓存全命中 5.49/10.97/21.94/32.91/54.84，冷专家只多0.15~1.46h）；连续单卡墙钟≈上述GPU·h，历史停顿系数下 8.34/16.67/33.35/50.02/83.37h；磁盘（B2轨迹+evidence图+专家缓存+训练JSON）5.21/10.41/20.81/31.22/52.03GB；当前空闲{m['disk']['free_gib']}GiB（约51.0GB）可容500~3000，5000不足须扩容或裁剪，建议若做5000扩容+70~100GiB至总容量320~350GiB（或保证可用≥100GiB）。小LLM Qwen3-1.7B LoRA 5折CV粗估 GPU 1.3–2.6h→12.8–25.6h、显存8–16GiB（未运行，待§15.5/15.6实测）；sklearn/XGB CPU<0.5h。推荐第一轮500有效轨迹（R180/G110/T160/E50，需运行~510次），按来源组件分层分组5折（每折≈100验证），许可未核实项先确认；DocTamper/OpenForensics暂缓。
- **交付/验证**：`docs/development/PHASE15_DATA_INVENTORY.md`（含全表/8问回答/风险/下一阶段代码清单）；`sft_data/phase15_data_inventory_20270102/`（`dataset_inventory.csv/json`、`summary.json`、`frozen_exclusion_audit.json`、`exact_duplicate_groups.json`、`domain_availability.json`、`license_availability.json`、`historical_usage.json`、`unlabeled_and_restricted_assets.json`、`g_cost_baseline_measured.json`、`cost_estimates_500_5000.csv/json`、`final_input_schema.json`、`anonymized_input_examples.json`、`near_dup_pilot.json`等）；脚本 `phase15_inventory_common.py`、`phase15_build_summary.py`、`phase15_near_dup_audit.py`、`phase15_build_schema_examples.py`、`phase15_cost_model.py`、`test_phase15_inventory.py`（7/7通过）。云端大文件/原始 items checkpoint/logs 不入 Git；`.gitignore` 清理 dataset 等未跟踪文件。
- **边界/停止点**：未选样、未运行 B2/专家、未训练、未改冻结Base/A–J历史结果/统一工作台；main未合并；等待审核盘点、许可与扩容决策后再进入 §15.2。
"""
        plan.write_text(txt + add, encoding="utf-8")
    else:
        plan.write_text(txt, encoding="utf-8")
    # ---------------- KNOWN_ISSUES.md ----------------
    ki = ROOT / "KNOWN_ISSUES.md"
    kt = ki.read_text()
    if "## §15.1 训练数据资源、深判轨迹接口与算力成本盘点" not in kt:
        kadd = f"""

## §15.1 训练数据资源、深判轨迹接口与算力成本盘点（2027-01-02）

- **KI-15.1-01（训练许可缺口）**：本地可核的明确研究/非商业/学术许可仅覆盖 6 个数据集 38,661 行（精确唯一 38,608；AIForge CC BY-NC-SA 4.0、AutoSplice 学术非商业、COVERAGE 非商业研究、Korus 教育研究、Chameleon 本地记录仅学术、Synthbuster/RAISE 非商业但合成部分待确认）；CoCoGlide 618 行需逐图 Flickr/CC 许可审核；其余 12 个数据集 83,537 行（精确唯一 81,398，含全部 E、DocTamper、OpenForensics、FakeFlickr、FFHQ-FM、GenImage、WildRF、IMD2020、CASIA 等）本地无明确许可文件，入训练池前必须获上游条款/负责人确认。MNW 1,100 行（R100/G1,000）明确仅评测禁止训练；CORD 100 无真值。不得把未核实许可数据集直接计入“可训练量”。
- **KI-15.1-02（来源组导致可用量收缩）**：严格同源隔离后 Columbia auth-tile 图（96 auth+180 splc 巨型连通组件）使 T 清零、仅剩 69 张孤立 R；OpenForensics 全部 9 张 real-only R 已在冻结 formal 中，剩余 R=0/T7,199（polygon 非像素 mask）；AIGI-Bench 仅剩 13（R12/G1）；Synthbuster G 仅剩 7（R867）；FFHQ-FM 跨 GAN/Diffusion 354 个共享身份组、冻结后剩 1,620 行（R875/T745）；FakeFlickr 剩余 726 源/7,260 行且每组 10 行强相关；E 类仅 FakeFlickr+EditBench，剩余 2,968 行但只有 790 个独立来源组。§15.2 必须按来源组件分组划分，禁止按行随机切分；如要复用 Columbia T 需负责人显式接受共享 auth-tile 风险。
- **KI-15.1-03（精确重复与跨数据集泄漏发现）**：全池 CRC32+size→SHA-256 复核 2,701 个精确重复组（多出 3,225 行）：Chameleon real↔GenImage Real 1,000 对完全同图（跨数据集唯一例子；冻结19张 GenImage Real导致额外移除19张 Chameleon）、WildRF 445 对跨 split/平台（冻结后仍有418对）、DocTamper 50,000中有1,722行重复（904对/193三连/最大15连，去重48,243）、Chameleon内部16对、IMD2020 4组、AIForge 19组/6组、Synthbuster RAISE 6对、GenImage SD15 1对。原冻结测试集本身仍保持其冻结口径不回改，但开发池已剔除冻结组件的全部同源/精确重复行（原130,469行移除6,553行→123,916行；全局精确唯一120,743张/104,806来源组件）。
- **KI-15.1-04（感知近重复未全池穷举）**：结构/精确重复已全量核对，但 dHash≤4+aHash≤6+aspect≤0.05 的感知近重复全池扫描需解码130,469图，当前0.5 CPU/2GiB cgroup下耗时数小时（AIForge PNG 3.4张/s、FakeFlickr PNG 8.6张/s），本轮未强跑；已提供 `phase15_near_dup_audit.py`（快速试点113张0命中）。第4节可用量是未扣感知近重复的上界；§15.2候选池必须运行该筛选（重点 OpenForensics 连续帧、AIForge 模板、重编码近邻）并记录扣除依据。
- **KI-15.1-05（B2显存极紧与冷启动专家并发风险）**：冻结G formal 2000 实测峰值显存 49,092.1 MiB（47.94 GiB）/49,140 MiB设备，余量约48MiB；vLLM配置 gpu_memory_utilization0.78+mm缓存4GB+c4。开发池冷启动专家需要额外加载，若与vLLM并发可能OOM；正式G运行real_experts=false且PROBE/TruFor缓存命中（PIM遥测cached=false为已知KI-14199-7-01漏报，实测0.039s/次）。48GB 显存够 B2 单独运行但不宽裕；必须先用小批量验证冷启动专家串行/显存方案（不改冻结语义）；小型1.7B LoRA估8–16GiB、全参24–36GiB（推算待§15.5验证），4B全参不适合48GB；B2/专家/训练不得并发同卡。
- **KI-15.1-06（磁盘容量与5000档限制）**：数据盘250GiB已用81%，可用47.5GiB（51.0GB）；500–3000档全档案估5.2/10.4/20.8/31.2GB可容纳（3000后余~20GiB）；5000档估52.0GB（+小LLM checkpoint/工作副本5–30GB）超出当前空闲且不满足≥8GiB guard。若确定推进5000需扩容至总容量约320–350GiB（可用≥100GiB）或裁剪 records.json/证据图/仅留必要map；只做2000档可暂不扩容。成本表由冻结G实测外推：2000≈21.53h批wall/31.88h日历跨度/92.9图每小时；500→5000冷启动GPU·h约5.64/11.26/22.52/33.78/56.30；缓存命中仅省专家0.15~1.46h（formal缓存属冻结测试不可用于开发池，历史eval260上限仅≤0.074h）。
"""
        ki.write_text(kt + kadd, encoding="utf-8")
    # ---------------- claude_operation_log.md ----------------
    lg = ROOT / "claude_operation_log.md"
    lt = lg.read_text()
    marker = "## §15.1　"
    if marker not in lt:
        ladd = f"""

## §15.1　{ts}　训练数据资源、深判轨迹接口与算力成本盘点（只读，离线）

- 执行者为 Claude Code。分支 `codex/final-decision-model`，基于 `origin/main` `8282b59ec43fefec9cf41aef4c8c32ff495c8fb4`；正式 Base `ff2f5370` 未改，main `a6138164` 未合并/未改。未正式选样、未运行 MLLM/专家/GPU、未训练、未修改任何运行时/历史数据。
- 输入与边界：读取 `plan.md`、`claude_operation_log.md`、`KNOWN_ISSUES.md`、`BASELINE.md`、`docs/archive/phase14/README.md`；只读扫描 `dataset/` 全部原始数据集/归档（AIF、zip、LMDB、tar、目录）、历史 manifest、`benchmark2000_v1/truth.json`+reserve+source_provenance、G formal 2000 records/traces/专家测量与吞吐。云端 `dataset/` 未跟踪文件通过 `.gitignore` 归为本地资产，不入 Git。
- 数据盘点：原始 labeled 池 130,469 行（R30,352/G25,216/T70,781/E4,120）；精确重复 CRC32+size→SHA-256 验证 {len(inv['duplicate_groups'])} 组/多出3,225行（含 Chameleon↔GenImage Real 1,000 对跨数据集完全同图、WildRF 445 对、DocTamper 1,722 行、AIForge/IMD/Synth 内部重复）；同源结构组含 AIForge page_group、CASIA base、IMD 文件夹、FakeFlickr source_id、Synthbuster stem、FFHQ 跨子集身份、Columbia auth-tile 组件（96 auth+180 splc 巨组件）。排除冻结 formal2000+reserve200 整条组件+精确重复后移除6,553行→剩余123,916行→全局精确去重120,743独立图（R27,291/G23,828/T66,656/E2,968）→104,806来源组件；重点收缩：Columbia 仅69 R/0 T、OpenForensics R=0/T7,199、AIGI 13、Synthbuster G7/R867、FFHQ-FM 1,620行、FakeFlickr 726源/7,260行（E2,904）、AIForge 5,870行、AutoSplice 5,894行、Korus 132、COVERAGE 68、DocTamper 49,962 T/无R。许可分类：documented研究/非商业/学术38,661行（38,608独立图）、CoCoGlide逐图审核618、unverified 83,537（81,398独立图）、MNW评测禁用1,100、CORD无标注100。感知近重复全池未穷举（脚本已附，113张快速试点0命中），可用量为结构/精确重复上界。
- 接口/schema：冻结 G formal 2000 label=null；调用 PROBE1984/TruFor1997/PIM389（4370次=2.185/样本）；synthesis completed1963/系统失败37（验证失败36+无法解析1）/主动弃权83；executed_order 与 evidence_audit measured 2000/2000一致、failures0；文本长度 report/reasoning/synthesis 均值80/512/338字符。完成 `phase15_final_input_v1` schema（白名单：measurement_status、三专家原始证据+候选区域、跨专家空间关系、前级 verdict/local/reason/report/synthesis、可见决策笔记、证据ID；排除dataset/path/truth/sample_id/未调用缓存；系统失败v1不训练）与5个匿名示例（真实/整图生成/局部篡改/主动弃权/系统失败），泄露扫描通过。缓存复用规则：输入字节SHA+权重SHA+recipe/预处理/阈值/输出语义完全一致才可复用，且只允许B2实际调用工具；formal2000缓存属冻结测试开发池不可用，历史eval260 260样本缓存上限节省≤0.074 GPU·h，默认冷启动。
- 算力/存储：G formal 2000 实测 batch wall 合计{m['batch_wall_sum_h']}h、日历跨度{m['span_h']}h、吞吐{m['throughput_images_per_hour_batch_wall']}图/h、有效38.75s/尝试、峰值显存{m['gpu_peak_used_gib_max']}GiB/48GiB(49,140MiB，余量~48MiB)；冷专家A/B/C实测0.1744/0.8165/0.2162 s/张，加权1.0303s/尝试。500→5000有效轨迹需运行510/1019/2038/3057/5095次；冷启动GPU·h 5.64/11.26/22.52/33.78/56.30（缓存全命中5.49/10.97/21.94/32.91/54.84）；连续墙钟同GPU·h，历史停顿系数1.481×下8.34/16.67/33.35/50.02/83.37h；磁盘5.21/10.41/20.81/31.22/52.03GB；当前数据盘剩余{m['disk']['free_gib']}GiB，500–3000可容，5000不足须扩容（建议+70~100GiB至总容量320~350GiB/可用≥100GiB或裁剪）；小LLM Qwen3-1.7B LoRA 5折CV粗估1.3–2.6h→12.8–25.6 GPU·h、8–16GiB（未运行），sklearn/XGB CPU<0.5h。推荐第一轮500有效轨迹（R180/G110/T160/E50，约510次）按来源组件分层分组5折（每折≈100验证），先低成本基线再小LLM；许可未核实项先确认。
- 交付/验证：`docs/development/PHASE15_DATA_INVENTORY.md`；`sft_data/phase15_data_inventory_20270102/`（dataset_inventory/summary/frozen_exclusion_audit/exact_duplicate_groups/domain_availability/license_availability/historical_usage/unlabeled_and_restricted_assets/g_cost_baseline_measured/cost_estimates_500_5000/final_input_schema/anonymized_input_examples/near_dup_pilot JSON/CSV）；脚本 `scripts/phase15_inventory_common.py`、`phase15_build_summary.py`、`phase15_near_dup_audit.py`、`phase15_build_schema_examples.py`、`phase15_cost_model.py`、`test_phase15_inventory.py`（7/7通过）；更新 plan/KNOWN_ISSUES/本日志与 `.gitignore`（忽略 dataset 等未跟踪云端资产及本轮 raw_items/log checkpoint）。未改Base/A–J结果/冻结数据。
- 问题编号：KI-15.1-01~06（许可缺口、同源收缩、精确重复、感知近重复范围、显存紧与冷启动专家并发、磁盘/5000档）。停止于 §15.1 完成，等待审核许可/扩容后再开展 §15.2；未选样、未运行B2/专家、未训练。
"""
        lg.write_text(lt + ladd, encoding="utf-8")
    print(json.dumps({"ts": ts, "iso_ts": iso_ts, "plan_updated": "## §15.1 盘点完成记录" in plan.read_text()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
