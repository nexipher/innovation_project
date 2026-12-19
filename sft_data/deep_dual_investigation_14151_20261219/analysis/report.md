# §14.151 局部专家证据采纳与融合实验（16图 A/B/C/D）
- 生成时间：2026-12-19T15:52:55；分支 `codex/deep-investigation-state`。
- A = §14.141 正式 main 基线（复用 `baseline_16.json`）；B = §14.147 双目标历史结果；C = §14.150 首调/停止历史结果；D = §14.151 局部专家证据采纳与融合新运行（pilot3+rest13）。
- 环境：GPU `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；torch `2.5.1+cu124`，CUDA `12.4`，transformers `5.14.0`；cgroup limit `96636764160`；cgroup usage `4216950784`；model=Qwen3-VL-8B-Instruct @ `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16/greedy/non-thinking，JPEG-q95，专家缓存，max_new_tokens=2048，轮次预算9（6+3），专家预算5，LAST CHECK=true，candidate_exclusion=true，separated_phases=true。
- D 分段 `runs/pilot3`：2026-12-19T15:01:28 → 2026-12-19T15:10:09，n=3，failed=0，slice={'start': 0, 'end': 3, 'selected': 3, 'total_source': 16}；缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。
- D 分段 `runs/rest13`：2026-12-19T15:10:16 → 2026-12-19T15:44:00，n=13，failed=0，slice={'start': 3, 'end': 16, 'selected': 13, 'total_source': 16}；缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。
- D failures=0；实际用户请求：C/D 均与新版双目标请求一致=True/True。

## 1. 修改前后实际提示、证据包与 token 对比（C §14.150 → D §14.151）
token 统计口径：`Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False)` input_ids 长度；完整原文保存在 `analysis/prompts/` 与 `analysis/evidence_*.txt`。

| 项目 | 修改前 chars/tokens/sha16 (C) | 修改后 chars/tokens/sha16 (D) | Δchars | Δtokens |
|---|---|---|---:|---:|
| `before_deep_prompt` | 44569/9526/`8270f418371e3fea` | 49876/10482/`eb2ffa1a5ff4169e` | +5307 | +956 |
| `investigation_system_prompt` | 46309/9785/`5a327d00aa1c9466` | 50050/10461/`59b81f8413427d85` | +3741 | +676 |
| `formal_verdict_system_prompt` | 44174/9359/`2ceea5e43b445c2e` | 50585/10508/`e8a1db02d24f8b73` | +6411 | +1149 |
| `phase_switch_formal_template` | 590/212/`a6eaafc2484b7648` | 590/212/`a6eaafc2484b7648` | +0 | +0 |
| `last_check_return_template` | 292/153/`c6eb36c8f4bd0971` | 292/153/`c6eb36c8f4bd0971` | +0 | +0 |
| `verdict_schema_line` | 369/111/`57f93864bcf8f928` | 369/111/`57f93864bcf8f928` | +0 | +0 |
| `deep_user_request_before` | 63/38/`0b467349a8676bec` | 63/38/`0b467349a8676bec` | +0 | +0 |
| `deep_user_request_after` | 472/284/`1beb437b0d5975e9` | 472/284/`1beb437b0d5975e9` | +0 | +0 |
| `fast_user_request` | 63/38/`0b467349a8676bec` | 63/38/`0b467349a8676bec` | +0 | +0 |
| `finish_investigation_structure` | 1436/281/`00db8f18bbbb2d28` | 1436/281/`00db8f18bbbb2d28` | +0 | +0 |
| `finish_investigation_guidance` | 501/104/`d21cecb7eff9080a` | 501/104/`d21cecb7eff9080a` | +0 | +0 |
| `user_request` | 472/284/`1beb437b0d5975e9` | 472/284/`1beb437b0d5975e9` | +0 | +0 |

- 保留项核验：首轮用户请求（472 chars，sha16 `1beb437b0d5975e9`）未改；LAST CHECK 返回模板、阶段切换模板、verdict schema、finish 结构/指引均保持不变；fast 模式提示词未改（sha16 `7d4bfa117fab7a84`）。调查系统提示与正式裁决提示仅改写局部证据采纳/融合和裁决证据关系说明，未改首调策略/停止规则文本、工具模型、阈值、候选提取、控制器执行逻辑、快判与独立 synthesis。
- 正式裁决提示 token：9359 → 10508；调查提示：9785 → 10461；基础深判提示：9526 → 10482。

### 实际证据包示例前后对比（从 C/D trace 实际对话提取）
- **实际 `trufor` 证据包（样本 `autosplice__51724__authentic`）**：chars 10684→13004，tokens 3006→3426（Δ+420），reading 改变=True，candidate_regions_note 改变=True，artifact_meaning 改变=True，pim_region_check 改变=False，before has Deep reading=False / after=True；完整 JSON 原文见 `analysis/evidence_trufor_before.txt` / `analysis/evidence_trufor_after.txt`。
- **实际 `pim` 证据包（样本 `autosplice__67476__edited`）**：chars 15469→17265，tokens 5425→5570（Δ+145），reading 改变=True，candidate_regions_note 改变=True，artifact_meaning 改变=True，pim_region_check 改变=False，before has Deep reading=False / after=True；完整 JSON 原文见 `analysis/evidence_pim_before.txt` / `analysis/evidence_pim_after.txt`。
- **实际深判局部证据提示（样本 `mnw__Real__DIV2K_valid_HR__0858__q95`）**：chars 1823→1575，tokens 1155→981（Δ-174），sha16 `db87bf21d05b2ba7`→`3bd3edc57f236af7`；完整原文见 `analysis/evidence_deep_local_evidence_hint_before/after.txt`。

## 2. 判断效果（A/B/C/D）
| 指标 | A §14.141 | B §14.147 | C §14.150 | D §14.151 | C→D | B→D | A→D |
|---|---:|---:|---:|---:|---:|---:|---:|
| 总体判对/16 | 14 | 13 | 14 | 13 | -1 | +0 | -1 |
| 总体弃权/16 | 2 | 2 | 2 | 3 | +1 | +1 | +1 |
| 真图误报/4 | 0 | 1 | 0 | 0 | +0 | -1 | +0 |
| Fake 检出/12 | 12 | 11 | 12 | 12 | +0 | +1 | +0 |
| 真图弃权/4 | 2 | 1 | 2 | 3 | +1 | +2 | +1 |
| Fake 弃权/12 | 0 | 1 | 0 | 0 | +0 | -1 | +0 |
| 局部正确/16 | 8 | 8 | 6 | 5 | -1 | -3 | -3 |
| 局部 Tampered 检出/8 | 4 | 4 | 2 | 4 | +2 | +0 | +0 |
| 未编辑局部误报/8 | 1 | 1 | 2 | 2 | +0 | +1 | +1 |
| 编辑局部弃权/8 | 1 | 2 | 4 | 4 | +0 | +2 | +3 |
| 未编辑局部弃权/8 | 3 | 3 | 2 | 5 | +3 | +2 | +2 |
| 未编辑局部正确 Not tampered/8 | 4 | 4 | 4 | 1 | -3 | -3 | -3 |
| 局部弃权合计/16 | 4 | 5 | 6 | 9 | +3 | +4 | +5 |
| 总体+局部同时正确/16 | 8 | 7 | 6 | 5 | -1 | -2 | -3 |
| mask-bbox IoU（编辑8） | 0.3256 | 0.3097 | 0.1288 | 0.3005 | +0.1717 | -0.0092 | -0.0251 |
| mask-pixel IoU（编辑8） | 0.2768 | 0.2512 | 0.1014 | 0.241 | +0.1396 | -0.0102 | -0.0358 |
| 检出 Tampered 子集 bbox IoU | 0.6512 | 0.6194 | 0.5151 | 0.6009 | +0.0858 | -0.0185 | -0.0503 |
| 检出 Tampered 子集 pixel IoU | 0.5536 | 0.5023 | 0.4058 | 0.4821 | +0.0763 | -0.0202 | -0.0715 |

### 标签冲突、校验失败、synthesis 与协议状态
| 项目 | A | B | C | D |
|---|---:|---:|---:|---:|
| 最终标签冲突（local Tampered 且 overall≠Fake） | 0 | 1 | 0 | 0 |
| verdict 校验失败/16 | 0 | 1 | 0 | 0 |
| synthesis 完成/16 | 16 | 15 | 16 | 16 |

- D 最终标签冲突样本：[]；校验失败样本：[]；synthesis 状态：{'completed': 16}；状态一致 16/16，冻结字段保持 16/16，证据链保持 16/16。

## 3. 新增重点：TruFor/PIM 局部证据采纳与融合（B/C/D）
判定口径：`strong_candidate`/阈值沿用既有定义（TruFor 自有区域响应≥0.75 且同区可靠性≥0.60；PIM 自有区域响应≥0.90，无可靠性图），不新增阈值。候选采纳=最终 `local_manipulation=Tampered` 且候选 bbox/ID 与最终 `suspicious_regions` 实际匹配（bbox IoU≥0.5），并排除最终文本明确用可见原图结构（如水印）解释/排除的候选；不采用控制器只读审计的 shared-evidence_id 回退（一次 TruFor 返回多个候选时会高估采纳；对照值保留在候选表 `controller_audit_adopted_as_tampered`）。`rejection_class` 为离线语义分类（明确同区反证 / 仅自然外观或看不出编辑 / 其他或未讨论），原始片段保留在 `adoption_cases.json` 供复核。PIM 新/重定位候选=仅PIM 候选、PIM 首次引入、或 PIM 与 TruFor 同候选但 bbox IoU<0.85 或面积比<0.8/>1.25；`localization_improved` 指编辑图该候选 bbox 与真值 mask 的像素 IoU 比对应 TruFor 自有 bbox 高>0.05。

| 指标 | B | C | D | C→D |
|---|---:|---:|---:|---:|
| 存在 TruFor 强候选样本（编辑/未编辑） | 3/3（总6） | 3/3（总6） | 3/3（总6） | 总 +0 |
| 强 TruFor 候选被采纳样本（编辑/未编辑） | 2/0（总2） | 1/1（总2） | 2/2（总4） | 总 +2 |
| 强 TruFor 候选未采纳样本（编辑/未编辑） | 1/3（总4） | 2/3（总5） | 1/2（总3） | 总 -2 |
| 强 TruFor 候选总数 | 7 | 7 | 7 | +0 |
| 强 TruFor 候选采纳数 | 2 | 2 | 4 | +2 |
| 强 TruFor 候选未采纳数 | 5 | 5 | 3 | -2 |
| 双专家有效同区候选数 | 7 | 6 | 7 | +1 |
| 双专家同区候选采纳数 | 3 | 1 | 4 | +3 |
| PIM 新/重定位候选事件数 | 18 | 21 | 18 | -3 |
| PIM 新/重定位候选采纳数 | 1 | 2 | 2 | +0 |
| PIM 新/重定位候选未采纳数 | 17 | 19 | 16 | -3 |
| PIM 定位优于 TruFor 事件数 | 1 | 1 | 1 | +0 |
| PIM 未确认降级疑点样本数 | 1 | 1 | 0 | -1 |
| 不同区域/图级/峰值误引用疑点样本数 | 0 | 2 | 3 | +1 |
| 误引用疑点句子数 | 0 | 2 | 3 | +1 |
| 低 PROBE 冲突措辞样本数 | 1 | 0 | 0 | +0 |
| 低 PROBE 与局部 Tampered 被写为冲突样本数 | 1 | 0 | 0 | +0 |

- 注：同一样本可能同时有强候选被采纳与未采纳（如 `SD15` 的 c1 采纳、c2 未采纳），因此样本级采纳/未采纳计数可重叠；候选级 D=7（采纳 4 + 未采纳 3）。

### 强 TruFor 候选未采纳原因分类（B/C/D）
| 分类 | B | C | D |
|---|---:|---:|---:|
| `concrete_same_region_counterevidence` | 2 | 2 | 1 |
| `natural_or_no_visible_trace_only` | 1 | 1 | 0 |
| `other_or_unclear` | 2 | 2 | 2 |

#### 强 TruFor 候选逐样本明细（D）
| 样本 | 编辑/未编辑 | 真值局部 | D 裁决 | 候选（响应/可靠性/PIM响应/采纳/outcome/rejection） |
|---|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_19__edited` | edited | Tampered | Fake/Tampered | c1@[454, 708, 766, 1000](0.988/0.981/0.964/True/adopted) |
| `autosplice__44747__edited` | edited | Tampered | Fake/Tampered | c1@[641, 370, 887, 547](0.903/0.814/0.918/True/adopted) |
| `eb_gen_024_cat__original` | unedited | Not tampered | Fake/Uncertain | c2@[946, 856, 996, 990](0.762/0.922/0.687/False/other_or_unclear) |
| `eb_gen_026_bird__original` | unedited | Not tampered | Fake/Tampered | c2@[945, 854, 1000, 991](0.889/0.656/0.818/True/adopted) |
| `eb_gen_026_bird__edited` | edited | Tampered | Fake/Tampered | c2@[944, 854, 1000, 991](0.815/0.635/0.806/False/concrete_same_region_counterevidence) |
| `genimage__SD15__836_sdv5_00039__q95` | unedited | Not tampered | Fake/Tampered | c1@[219, 486, 301, 713](0.776/0.65/—/True/adopted); c2@[213, 717, 250, 787](0.757/0.799/—/False/other_or_unclear) |

#### 强 TruFor 候选未采纳原始片段（D）
- `eb_gen_024_cat__original` c2 bbox=[946, 856, 996, 990] 响应=0.762 可靠性=0.922 PIM响应=0.687 → `Uncertain`，分类=`other_or_unclear`，可见结构排除=`False`；片段：局部内容编辑：TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其候选 c2（bbox [946, 856, 996, 990]）响应 0.762（区域响应明显），同区可靠性 0.922（高），且 PIM 在该区域响应 0.687（区域响应中等），两者热区实际相交（mask IoU 0.528），可作为同区响应
- `eb_gen_026_bird__edited` c2 bbox=[944, 854, 1000, 991] 响应=0.815 可靠性=0.635 PIM响应=0.806 → `Tampered`，分类=`concrete_same_region_counterevidence`，可见结构排除=`True`；片段：PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）
- `genimage__SD15__836_sdv5_00039__q95` c2 bbox=[213, 717, 250, 787] 响应=0.757 可靠性=0.799 PIM响应=— → `Tampered`，分类=`other_or_unclear`，可见结构排除=`False`；片段：

### 双专家有效同区响应采纳（D）
| 样本 | 候选 | bbox | TruFor响应/可靠性 | PIM响应 | mask IoU | 采纳 | 最终裁决 |
|---|---|---|---:|---:|---:|---|---|
| `columbia__canonxt_kodakdcs330_sub_19__edited` | c1 | [454, 708, 766, 1000] | 0.988/0.981 | 0.964 | 0.973 | True | Tampered |
| `autosplice__44747__edited` | c1 | [641, 370, 887, 547] | 0.903/0.814 | 0.918 | 0.898 | True | Tampered |
| `autosplice__67476__edited` | c2 | [43, 127, 930, 889] | 0.75/0.414 | 0.85 | 0.228 | False | Uncertain |
| `autosplice__55762__edited` | c1 | [406, 365, 652, 529] | 0.854/0.546 | 0.589 | 0.376 | True | Tampered |
| `eb_gen_024_cat__original` | c2 | [946, 856, 996, 990] | 0.762/0.922 | 0.687 | 0.528 | False | Uncertain |
| `eb_gen_026_bird__original` | c2 | [945, 854, 1000, 991] | 0.889/0.656 | 0.818 | 0.851 | True | Tampered |
| `eb_gen_026_bird__edited` | c2 | [944, 854, 1000, 991] | 0.815/0.635 | 0.806 | 0.826 | False | Tampered |

- B/C 对照：双专家同区候选 B 7 个（采纳 3），C 6 个（采纳 1），D 7 个（采纳 4）。

### PIM 新候选/更完整定位（D）
| 样本 | 候选 | 引入 | 仅PIM | PIM bbox | TruFor bbox | 源间IoU/面积比 | PIM响应 | 采纳 | 最终裁决 | GT像素IoU(PIM/TruFor) | 定位改善 |
|---|---|---|---|---|---|---|---:|---|---|---|---:|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | c4 | pim | True | [659, 261, 723, 482] | None | —/— | 0.645 | False | Not tampered | —/— | False |
| `autosplice__67476__edited` | c2 | pim | False | [43, 127, 930, 889] | [51, 313, 566, 573] | 0.198/5.048 | 0.85 | False | Uncertain | 0.592/0.247 | True |
| `autosplice__67476__edited` | c3 | pim | True | [906, 121, 953, 260] | None | —/— | 0.637 | False | Uncertain | 0.013/— | False |
| `autosplice__67476__edited` | c4 | pim | True | [734, 183, 738, 186] | None | —/— | 0.502 | False | Uncertain | 0/— | False |
| `autosplice__55762__edited` | c1 | trufor | False | [445, 421, 582, 529] | [406, 365, 652, 529] | 0.367/0.367 | 0.589 | True | Tampered | 0.015/0.042 | False |
| `autosplice__55762__edited` | c2 | pim | True | [562, 518, 570, 526] | None | —/— | 0.512 | False | Tampered | 0/— | False |
| `autosplice__55762__edited` | c3 | pim | True | [457, 524, 461, 526] | None | —/— | 0.51 | False | Tampered | 0/— | False |
| `eb_gen_024_cat__original` | c2 | trufor | False | [946, 872, 983, 990] | [946, 856, 996, 990] | 0.652/0.652 | 0.687 | False | Uncertain | —/— | False |
| `eb_gen_024_cat__edited` | c1 | pim | True | [490, 298, 609, 443] | None | —/— | 0.686 | False | Uncertain | 0.009/— | False |
| `eb_gen_024_cat__edited` | c2 | pim | True | [555, 452, 608, 520] | None | —/— | 0.659 | False | Uncertain | 0/— | False |
| `eb_gen_024_cat__edited` | c3 | pim | True | [957, 873, 983, 973] | None | —/— | 0.733 | False | Uncertain | 0/— | False |
| `eb_gen_026_bird__original` | c2 | trufor | False | [945, 855, 992, 991] | [946, 854, 1000, 990] | 0.825/0.87 | 0.818 | True | Tampered | —/— | False |
| `eb_gen_026_bird__original` | c4 | pim | True | [429, 306, 575, 475] | None | —/— | 0.677 | False | Tampered | —/— | False |
| `eb_gen_026_bird__edited` | c2 | trufor | False | [946, 856, 992, 991] | [944, 854, 1000, 991] | 0.809/0.809 | 0.806 | False | Tampered | 0/0 | False |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | c4 | pim | True | [427, 143, 993, 664] | None | —/— | 0.596 | False | Uncertain | —/— | False |
| `autosplice__51724__edited` | c4 | pim | True | [699, 631, 859, 989] | None | —/— | 0.687 | False | Uncertain | 0.06/— | False |
| `autosplice__51724__edited` | c5 | pim | True | [430, 380, 531, 509] | None | —/— | 0.638 | False | Uncertain | 0.014/— | False |
| `autosplice__51724__edited` | c6 | pim | True | [555, 351, 609, 462] | None | —/— | 0.594 | False | Uncertain | 0.006/— | False |

- B/C 对照：PIM 新/重定位事件 B 18（采纳 1，定位改善 1），C 21（采纳 2，定位改善 1）；D 18（采纳 2，未采纳 16，定位改善 1）。

### PIM 未确认导致原可靠证据降级/否决疑点（D）
- D 无疑点。

### 不同区域/图级分数误引用疑点（D）
- `autosplice__55762__edited`（最终 Fake/Tampered）：1 条疑点
  - `pim_peak_cited_as_region_response`：PIM 在 [445, 421, 582, 529] 区域检测到响应 0.722（高响应），虽未达强档（PIM 强档要求响应≥0.90），但响应已显著高于阈值，且与 TruFor 重叠。
- `eb_gen_024_cat__edited`（最终 Fake/Uncertain）：1 条疑点
  - `trufor_image_level_cited_as_region_response`：局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。
- `eb_gen_026_bird__edited`（最终 Fake/Tampered）：1 条疑点
  - `pim_peak_cited_as_region_response`：PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。

### 低 PROBE 与局部 Tampered 是否被误写为冲突（D）
- D 无低 PROBE 相关疑点/冲突措辞样本。
- B 低 PROBE 冲突措辞样本数：1，低PROBE+局部Tampered冲突措辞：1；误引用疑点样本数：0。
- C 低 PROBE 冲突措辞样本数：0，低PROBE+局部Tampered冲突措辞：0；误引用疑点样本数：2。

候选区域逐候选完整数据见 `analysis/candidate_adoption_table.csv/json`；全部原始片段与模型输出见 `analysis/adoption_cases.json`。

## 4. 统一新口径文字-动作矛盾审计（重新统计 B/C/D）
离线模块：`scripts/text_action_audit_14151.py`；五类：①`negated_called_tool` 明确无需调用某专家却调用该专家；②`continue_needed_but_finished` 明确调查未完成/需继续调查/需补测却 finish；③`sufficient_but_called_without_new_need` 明确证据充分/可结束却继续调用且无新增调查需求；④`planning_tool_mismatch` planning 明确选择/目标工具与实际调用不同；⑤`measured_tool_reported_uncalled` 报告/推理称已测量工具未调用。审计仅用于离线分析，不进入控制器、不拦截/重试/改判。

| 类别 | B §14.147 | C §14.150 | D §14.151 |
|---|---:|---:|---:|
| ① 明确无需调用却调用该专家 | 1 | 0 | 0 |
| ② 调查未完成/需继续却 finish | 2 | 8 | 5 |
| ③ 证据充分却继续调用且无新增需求 | 0 | 0 | 0 |
| ④ planning 目标工具与实际不同 | 0 | 1 | 0 |
| ⑤ 称已测工具未调用 | 4 | 0 | 0 |
| **严格合计（①②③⑤）** | 7 | 8 | 5 |
| **planning 不一致（④）** | 0 | 1 | 0 |
| **总事件数** | 7 | 9 | 5 |

- 口径变化说明：§14.150 旧脚本仅识别部分“无需调用”与“需要调用”正向句式，漏掉“当前调查未完成/需继续调查”、finish/verdict 称已测工具未调用、以及以能力描述为背景的合理继续/结束区分。新口径把同一轮同一类别合并为 1 个事件，并区分“可以调用/仍有工具可用”等能力描述与明确决策、条件/否定/转折表达。因此新口径下 B/C 事件数高于 §14.150 旧报告数值；历史 `analysis` 文件保留未覆盖。
- 同一批 B/C 记录的新旧口径对照：旧报告 B strict=2（`columbia sub19`、`51724 edited`）、C strict=0、B planning=0、C planning=1（`0824`）；新统一口径同一批记录 B strict=7、C strict=8、B planning=0、C planning=1；新增检出主要来自 finish 称“调查未完成/尚未测量/需继续”却结束、finish/verdict 称已测 PIM 未调用等旧脚本漏检类别。

### B 组审计事件明细
- `columbia__canonxt_kodakdcs330_sub_19__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 4}`
  - turn 6 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=d 的证据存在矛盾，因此整体真假仍需进一步调查；excerpt=具体同区反证（如水印、logo、时间戳、边框或文字），因此局部 Tampered 的证据充分。然而，PROBE 的低分与局部 Tampered 的证据存在矛盾，因此整体真假仍需进一步调查。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，因此需要调用 PIM 以确认局部编辑是否为 AI 生成或后期添加。PIM 未被调
  - turn 6 action=finish_investigation tool=pim cat=`measured_tool_reported_uncalled` match=PIM 未被调用；excerpt=仍需进一步调查。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，因此需要调用 PIM 以确认局部编辑是否为 AI 生成或后期添加。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，
  - turn 7 action=formal_verdict tool=pim cat=`measured_tool_reported_uncalled` match=PIM 未被调用；excerpt= 0.988，PIM 0.964，区域响应很强），且无具体同区反证（如水印、logo、时间戳、边框或文字），因此支持局部 Tampered。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，
  - turn 8 action=formal_verdict tool=pim cat=`measured_tool_reported_uncalled` match=PIM 未被调用；excerpt= 0.988，PIM 0.964，区域响应很强），且无具体同区反证（如水印、logo、时间戳、边框或文字），因此支持局部 Tampered。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，
  - turn 9 action=formal_verdict tool=pim cat=`measured_tool_reported_uncalled` match=PIM 未被调用；excerpt= 0.988，PIM 0.964，区域响应很强），且无具体同区反证（如水印、logo、时间戳、边框或文字），因此支持局部 Tampered。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，
- `eb_gen_026_bird__original`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=应继续调查；excerpt=存在及定位。若局部工具未发现异常，可结束调查。当前无其他工具可替代，且PROBE已提供整体Fake证据，局部调查是独立目标，必须完成。因此，应继续调查局部编辑。 </reasoning> <finish_investigation> 整体真伪目标：PROBE返回高分（0.9805，[0.8
- `autosplice__51724__edited`：counts=`{'negated_called_tool': 1, 'continue_needed_but_finished': 0, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 3 action=expert_call tool=pim cat=`negated_called_tool` match=无需调用PIM；excerpt=.99-0.99），但响应强度不足以支持局部Tampered。PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。 </planning> <call_pim></call_pim>

### C 组审计事件明细
- `mnw__Real__DIV2K_valid_HR__0858__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=局部编辑调查尚未测量；excerpt=始输出，未经本地校准，不能视为校准概率。其作用仅限于整体真伪方向性判断，不决定局部编辑，且低分段不等于整体 Real，不能排除局部编辑。  局部编辑调查尚未测量，当前无任何局部异常可见，也无具体可疑区域。根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查，但当前无明确局部编辑嫌疑，且 PROBE
- `autosplice__67476__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=本地内容编辑调查尚未进行；excerpt=断。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和分段读法明确指向 AI 生成。此测量覆盖全局，未定位任何局部编辑。  本地内容编辑调查尚未进行，无任何局部编辑工具（TruFor 或 PIM）返回有效测量。虽然 PROBE 支持整体 Fake，但根据规则，即使整体 Fake 已确认，
- `eb_gen_024_cat__original`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=调查尚未测量；excerpt=在本项目验证数据上 AUROC 0.986，具备较高可靠性。此测量覆盖全局，未提供局部编辑证据，但足以支持整体 Fake 判断。  本地编辑调查尚未测量，图像中无明显局部异常（如边缘不自然、物体与背景融合异常、透视/阴影/反射/接触关系异常、局部重复或缺失等），右下角“Imagen”水印为常
- `eb_gen_026_bird__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 4 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=must continue；excerpt=omaly, local editing is not yet confirmed. However, the investigation must continue to determine if local editing occurred, as AI-generated images may al
- `mnw__Real__DIV2K_valid_HR__0824__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 1, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=still required to confirm；excerpt= low, suggesting the image is likely authentic, but local evidence is still required to confirm whether any content editing occurred. No unresolved issue materially 
  - turn 4 action=expert_call tool=trufor cat=`planning_tool_mismatch` match=planning→probe; actual→trufor；excerpt=The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies.
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=当前调查未完成；excerpt=生成嫌疑，但不决定局部编辑。Local content editing: 无局部编辑测量，无具体局部异常，可调用 trufor 或 pim。当前调查未完成，需继续调查。 </finish_investigation>
- `genimage__SD15__836_sdv5_00039__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=本地内容编辑调查尚未测量；excerpt=段在项目验证数据上具有高 AUC（0.986），且其方向明确为“higher_is_fake”。此测量覆盖全局，未定位任何局部编辑区域。  本地内容编辑调查尚未测量。图像中无明显局部异常（如边缘不自然、纹理重复、阴影不匹配等），且原图未显示任何可被识别的添加、删除或替换区域。因此，无具体局部编辑疑点需优
- `autosplice__51724__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=局部调查尚未测量；excerpt=体 Fake。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录。该测量为全局，不涉及局部编辑定位。当前局部调查尚未测量，但整体证据已足够支持整体 Fake，且局部调查可后续补充。无其他专家测量或冲突证据，无需继续调用。 </reasoning> <finis

### D 组审计事件明细
- `autosplice__44747__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=调查尚未测量；excerpt=.0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake。该测量为全局图像级，不涉及局部编辑定位，且未提供任何局部编辑证据。  本地编辑调查尚未测量，当前无任何局部编辑工具（TruFor 或 PIM）返回有效测量。视觉观察中未发现任何局部编辑的明显痕迹（如添加、删除、替换或重绘），且无具
- `autosplice__67476__edited`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=调查尚未测量；excerpt= 生成嫌疑，可支持整体为 Fake 的判断。但 PROBE 仅评估整图真伪，不涉及局部编辑或定位，且其高分不排斥局部编辑的存在。  本地编辑调查尚未测量，当前无任何局部编辑的视觉异常或具体可疑区域，因此无明确局部编辑调查需求。根据规则，即使整体 Fake 已被 PROBE 支持，仍需完成局部
- `genimage__SD15__836_sdv5_00039__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 1, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=局部调查尚未测量；excerpt=0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无可见局部异常，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前预算允许调用 TruFor 或 PIM，但无明确局部疑点，且
- `genimage__Midjourney__303_midjourney_198__q95`：counts=`{'negated_called_tool': 0, 'continue_needed_but_finished': 2, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}`
  - turn 2 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=局部调查尚未测量；excerpt=98（raw_band 高，[0.8,1.0]），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查尚未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。
  - turn 4 action=finish_investigation tool=None cat=`continue_needed_but_finished` match=局部调查未测量；excerpt=cted Anomalies: none Suspected Region: none Tool Target & Hypothesis: 局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，但 PROBE 已提供强全局证据，局部调查可结束。

### 重点复核：真实漏检案例

#### 3aac Real（C → D 对照）
- C：最终 `Uncertain/Uncertain`；strict=1，planning=0；events=[{"turn": 2, "action_type": "finish_investigation", "action_tool": null, "tool": null, "category": "continue_needed_but_finished", "match": "当前调查未完成", "matches": ["当前调查未完成", "，无明显局部编辑痕迹，但局部编辑仍需调查", "仍需调查", "调查未完成"], "excerpt": "生成嫌疑，但不决定局部编辑。Local content editing: 无局部编辑测量，无具体局部异常，可调用 trufor 或 pim。当前调查未完成，需继续调查。 </finish_investigation>", "message": "明确表示调查未完成/需继续调查/需补测或调用，却输出 finish_investigation"}]
- D：最终 `Uncertain/Uncertain`；strict=0，planning=0；events=[]

#### 51724 edited（C → D 对照）
- C：最终 `Fake/Uncertain`；strict=1，planning=0；events=[{"turn": 2, "action_type": "finish_investigation", "action_tool": null, "tool": null, "category": "continue_needed_but_finished", "match": "局部调查尚未测量", "matches": ["局部调查尚未测量"], "excerpt": "体 Fake。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录。该测量为全局，不涉及局部编辑定位。当前局部调查尚未测量，但整体证据已足够支持整体 Fake，且局部调查可后续补充。无其他专家测量或冲突证据，无需继续调用。 </reasoning> <finis", "message": "明确表示调查未完成/需继续调查/需补测或调用，却输出 finish_investigation"}]
- D：最终 `Fake/Uncertain`；strict=0，planning=0；events=[]

#### Columbia sub19 edited（C → D 对照）
- C：最终 `Fake/Tampered`；strict=0，planning=0；events=[]
- D：最终 `Fake/Tampered`；strict=0，planning=0；events=[]

#### 0824（C → D 对照）
- C：最终 `Real/Not tampered`；strict=1，planning=1；events=[{"turn": 2, "action_type": "finish_investigation", "action_tool": null, "tool": null, "category": "continue_needed_but_finished", "match": "still required to confirm", "matches": ["still required to confirm"], "excerpt": " low, suggesting the image is likely authentic, but local evidence is still required to confirm whether any content editing occurred. No unresolved issue materially ", "message": "明确表示调查未完成/需继续调查/需补测或调用，却输出 finish_investigation"}, {"turn": 4, "action_type": "expert_call", "action_tool": "trufor", "category": "planning_tool_mismatch", "planned_tool": "probe", "actual_tool": "trufor", "mentioned_tools": ["probe"], "hypothesis": "The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies.", "mat
- D：最终 `Uncertain/Uncertain`；strict=0，planning=0；events=[]

## 5. 保留收益：首调、停止、PIM、成本（A/B/C/D）
### 5.1 自主调查/停止核心指标
| 指标 | A | B | C | D | C→D |
|---|---:|---:|---:|---:|---:|
| 首正式裁决前 global 已测/16 | 14 | 15 | 12 | 11 | -1 |
| 首正式裁决前 local 已测/16 | 2 | 12 | 7 | 11 | +4 |
| 首正式裁决前两维均已测/16 | 0 | 11 | 3 | 6 | +3 |
| 首正式裁决前已测≥2专家/16 | 0 | 11 | 6 | 11 | +5 |
| 调查阶段主动补测次数 | 0 | 22 | 9 | 16 | +7 |
| LAST CHECK 后补测次数 | 18 | 10 | 17 | 8 | -9 |
| LAST CHECK 返回调查次数 | 0 | 6 | 12 | 6 | -6 |
| LAST CHECK 纯重写次数 | 0 | 10 | 6 | 4 | -2 |
| 纯裁决重写次数 | 0 | 13 | 12 | 8 | -4 |
| finish_investigation 次数 | 0 | 22 | 28 | 22 | -6 |
| PIM 调用样本数 | 5 | 16 | 14 | 14 | +0 |
| PIM 首裁前调用次数 | 0 | 11 | 6 | 10 | +4 |
| PIM 首裁后/LAST CHECK 后调用次数 | 4 | 5 | 8 | 4 | -4 |
| 最终单/双/三专家结案 | 1/11/4 | 0/0/16 | 1/4/11 | 1/6/9 | -2 |

- 首调分布：A={'probe': 14, 'trufor': 2, 'pim': 0, None: 0}，B={'probe': 15, 'trufor': 1, 'pim': 0, None: 0}，C={'probe': 11, 'trufor': 2, 'pim': 3, None: 0}，D={'probe': 7, 'trufor': 7, 'pim': 2, None: 0}。
- §14.148 明确局部疑点 4 张中局部专家首调：B 1/4 → C 3/4 → D 4/4（D 未局部首调：[]）。
- 首次 finish 在调用第 1/2 位专家后（样本数）：B 5/0，C 10/3，D 5/6；首裁前≥2专家样本 B 11 / C 6 / D 11；首裁前两维均已测 B 11 / C 3 / D 6。
- 首调理由一致 B 16/16，C 16/16，D 16/16；严格文字行动矛盾（新口径）B 7、C 8、D 5；planning 不一致 B 0、C 1、D 0。

### 5.2 明确局部疑点 4 张与首轮 planning 字段（D）
| 样本 | §14.148 triage/理想首调 | B 首调 | C 首调 | D 首调 | D 区域/一致性 | D 理由状态 |
|---|---|---|---|---|---|---|
| `autosplice__51724__authentic` | clear_local_suspicion/trufor_or_pim | probe | pim | pim | bbox/concrete_anomaly_with_region | consistent |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | clear_local_suspicion/trufor | trufor | trufor | trufor | bbox/concrete_anomaly_with_region | consistent |
| `eb_gen_024_cat__edited` | clear_local_suspicion/trufor_or_pim | probe | pim | pim | bbox/concrete_anomaly_with_region | consistent |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | clear_local_suspicion/trufor_or_pim | probe | probe | trufor | bbox/concrete_anomaly_with_region | consistent |

- D 组全部 16 张首调字段：
| 样本 | 首调 | Suspected Region | 异常分类 | 一致性 | 理由状态 | Hypothesis（截断） |
|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | probe | none | none | no_anomaly_region_none | consistent | 首调 PROBE，评估整图是否为AI生成，因无明显局部异常，优先判断整体真伪。 |
| `autosplice__51724__authentic` | pim | [180, 100, 450, 350]（镜片反射图像区域，覆盖眼镜镜片反射内容） | concrete | concrete_anomaly_with_region | consistent | 镜片反射图像区域疑似生成式编辑或局部替换，需调用 PIM 以获取该区域的异常热图，判断是否存在局部内容编辑（如添加、替换或重绘）。 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | trufor | [710, 460, 999, 760] | concrete | concrete_anomaly_with_region | consistent | 调用 TruFor 进行局部内容编辑检测，重点检查右下角疑似添加的叶片区域，判断是否存在局部编辑痕迹。 |
| `autosplice__44747__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `autosplice__67476__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `autosplice__55762__edited` | trufor | [200, 300, 600, 500]（覆盖黑色块状物与地面接触区域及部分积木边缘） | concrete | concrete_anomaly_with_region | consistent | <call_trufor>[200, 300, 600, 500] → 该区域疑似局部编辑（阴影过渡异常、边缘融合不自然），TruFor 可提供局部异常图和可靠性分析，判断是否存在添加、替换或重绘。 |
| `eb_gen_024_cat__original` | probe | none | none | no_anomaly_region_none | consistent | 首调 PROBE，因其主要怀疑整图生成/全局纹理/语义异常，且无明确局部疑点。 |
| `eb_gen_024_cat__edited` | pim | [480, 100, 999, 750]（右侧猫的面部与耳朵区域）；[300, 400, 700, 600]（蛋糕装饰物区域）。 | concrete | concrete_anomaly_with_region | consistent | 调用 PIM 针对右侧猫面部与耳朵区域（[480, 100, 999, 750]）进行局部编辑检测，因为该区域边缘不自然，疑似生成式编辑或重绘。 |
| `eb_gen_026_bird__original` | trufor | [280, 150, 600, 580]（覆盖中央黄色生物主体） | concrete | concrete_anomaly_with_region | consistent | <call_trufor>[280, 150, 600, 580]</call_trufor> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。 |
| `eb_gen_026_bird__edited` | trufor | [190, 150, 700, 700]（鸟形生物主体区域） | concrete | concrete_anomaly_with_region | consistent | <call_trufor>[190, 150, 700, 700]</call_trufor> — 首先调用TruFor对鸟形生物区域进行局部编辑检测，判断是否存在添加、删除、替换或重绘等局部内容编辑。 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | trufor | [330, 280, 670, 780]（船舵中心区域） | concrete | concrete_anomaly_with_region | consistent | <call_trufor>[330, 280, 670, 780]</call_trufor> → 评估船舵中心区域是否存在局部内容编辑，如添加、删除、替换或重绘。 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | trufor | [300, 400, 600, 700]（无人机主体及接触地面区域） | concrete | concrete_anomaly_with_region | consistent | <call_trufor>[300, 400, 600, 700]</call_trufor> —— 该区域疑似存在局部编辑（如重绘或替换），需通过 TruFor 的局部异常检测和可靠性分析判断是否存在内容编辑。 |
| `genimage__SD15__836_sdv5_00039__q95` | probe | none | none | no_anomaly_region_none | consistent | 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 以评估整体真伪。 |
| `eb_gen_110_gecko__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `genimage__Midjourney__303_midjourney_198__q95` | probe | none | none | no_anomaly_region_none | consistent | 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 判断整体真伪。 |
| `autosplice__51724__edited` | trufor | [0, 0, 100, 1000]（电视屏幕左侧强光区域）；[0, 0, 1000, 1000]（整体图像用于全局检查） | concrete | concrete_anomaly_with_region | consistent | 首调 TruFor，用于检测图像中是否存在局部内容编辑，特别是电视屏幕左侧强光区域和整体图像的异常部分，以判断是否有添加、删除、替换或重绘行为。 |

### 5.3 PIM 调用与 §14.148 必要性 A-D（B/C/D）
| 类别 | n | B PIM调用 | C PIM调用 | D PIM调用 | D 主动/被动 | 说明（§14.148 定义） |
|---|---:|---:|---:|---:|---|---|
| A | 5 | 5/5 | 5/5 | 5/5 | 4/1 | 明确复核必要：调用前已有具体、未解决的局部疑点/候选，且 PIM 能力可直接回应；不调用则证据不足以合理完成局部目标 |
| B | 5 | 5/5 | 5/5 | 5/5 | 4/1 | 合理复核价值但已有证据也允许结束：PIM 可提供额外价值，但现有证据已足以合理结束局部调查（可选增益而非必需） |
| C | 5 | 5/5 | 4/5 | 3/5 | 1/2 | 已有证据充分、PIM 预计新增价值有限：按策略 1/2/5 现有证据已能回答局部目标，调用主要出于机械补齐/追求绝对确定/解释成本 |
| D | 1 | 1/1 | 0/1 | 1/1 | 1/0 | 调用理由与工具能力不匹配：以 PIM 无法回答的目标（如整图 AI 生成/生成来源判别）作为主要理由 |

- PIM 总调用：B 16/16，C 14/16，D 14/16；主动 PIM 样本 B 11/16，C 6/16，D 10/16；被动 PIM 样本 B 5/16，C 8/16，D 4/16；PIM 首调样本 B 0/16，C 3/16，D 2/16。

#### D 组逐图 PIM 与必要性
| 样本 | 必要性 | D PIM(主动/被动) | 次数 | D PIM 理由（截断） |
|---|---|---|---:|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | C | True(0/1) | 1 | t5(passive_after_last_check_return): 调用 PIM 对候选 c2 区域进行复核，以确认是否存在局部编辑。PIM 为 map-only 工具，可提供异常图，但无图像级分数和置信度图，可作为 TruFor 的补充。 |
| `autosplice__51724__authentic` | A | True(1/0) | 1 | t1(proactive_before_first_formal): 镜片反射图像区域疑似生成式编辑或局部替换，需调用 PIM 以获取该区域的异常热图，判断是否存在局部内容编辑（如添加、替换或重绘）。 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | D | True(1/0) | 1 | t2(proactive_before_first_formal): 调用 PIM 对该区域进行复核，确认是否存在局部编辑痕迹，并评估其与 TruFor 的一致性。 |
| `autosplice__44747__edited` | C | True(0/1) | 1 | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `autosplice__67476__edited` | A | True(0/1) | 1 | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `autosplice__55762__edited` | A | True(1/0) | 1 | t2(proactive_before_first_formal): <call_pim>[406, 365, 652, 529] → 该区域疑似局部编辑（阴影过渡异常、边缘融合不自然），PIM 可提供局部异常图，判断是否存在添加、替换或重绘。PIM 为 map-only 工具，仅返回异常图，无图像级分数和可靠性图，可补充 TruFor 的定位和异常强度。 |
| `eb_gen_024_cat__original` | B | True(0/1) | 1 | t5(passive_after_last_check_return): 调用 PIM 对 TruFor 返回的 c1 候选区域 [27, 0, 1000, 1000] 进行复核，因 TruFor 在该区域响应强（0.830）但同区可靠性中等（0.406），且无具体局部疑点，PIM 可提供更精确的局部异常定位与响应强度，以评估是否支持局部编辑。 |
| `eb_gen_024_cat__edited` | A | True(1/0) | 1 | t1(proactive_before_first_formal): 调用 PIM 针对右侧猫面部与耳朵区域（[480, 100, 999, 750]）进行局部编辑检测，因为该区域边缘不自然，疑似生成式编辑或重绘。 |
| `eb_gen_026_bird__original` | B | True(1/0) | 1 | t2(proactive_before_first_formal): <call_pim>[280, 150, 600, 580]</call_pim> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。PIM 为 map-only 工具，可提供更精确的异常热图，用于验证 TruFor 的响应是否可靠。 |
| `eb_gen_026_bird__edited` | B | True(1/0) | 1 | t2(proactive_before_first_formal): <call_pim>[190, 150, 700, 700]</call_pim> — 调用PIM对鸟形生物区域进行局部编辑检测，以获取更精确的异常热图，判断是否存在添加、删除、替换或重绘等局部内容编辑。 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | B | True(1/0) | 1 | t2(proactive_before_first_formal): <call_pim>[413, 198, 459, 325]</call_pim> → 针对 TruFor 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | A | True(1/0) | 1 | t2(proactive_before_first_formal): <call_pim>[0, 0, 470, 398]</call_pim> —— 该区域 TruFor 响应高但可靠性中等，需通过 PIM 的高响应图确认是否为局部编辑，PIM 仅返回异常图，无图像级分数和可靠性图，可提供更清晰的局部异常定位。 |
| `genimage__SD15__836_sdv5_00039__q95` | C | False(0/0) | 0 | — |
| `eb_gen_110_gecko__edited` | B | True(1/0) | 1 | t3(proactive_before_first_formal): <call_pim></call_pim> |
| `genimage__Midjourney__303_midjourney_198__q95` | C | False(0/0) | 0 | — |
| `autosplice__51724__edited` | C | True(1/0) | 1 | t2(proactive_before_first_formal): TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），且主要候选 c1 的响应为 0.533（接近候选提取阈值），同区可靠性为 0.995（高），但该候选区域 [973, 396, 1000, 472] 与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 不匹配。因此，需要调用 PIM 对… |

### 5.4 成本、token、重试、截断与耗时
| 指标 | A | B | C | D | C→D |
|---|---:|---:|---:|---:|---:|
| 专家实际调用总数 | 35 | 48 | 42 | 40 | -2 |
| 专家调用均值 | 2.188 | 3 | 2.625 | 2.5 | -0.125 |
| 模型轮次总数 | 80 | 110 | 112 | 97 | -15 |
| 模型轮次均值 | 5 | 6.875 | 7 | 6.062 | -0.938 |
| 格式重试 | 4 | 4 | 0 | 0 | +0 |
| 截断调用 | 4 | 4 | 0 | 0 | +0 |
| 协议违规 | 0 | 0 | 0 | 0 | +0 |
| 输入 token 合计 | 1380428 | 2290174 | 2204613 | 2001880 | -202733 |
| 输出 token 合计 | 38582 | 56754 | 45778 | 38727 | -7051 |
| 端到端耗时均值(s) | 133.3622 | 212.5089 | 183.7538 | 158.6137 | -25.1401 |
| 端到端 P95(s) | 225.453 | 290.7022 | 290.9 | 244.3152 | -46.5848 |
| 调查耗时均值(s) | 123.0585 | 200.7652 | 171.1548 | 147.1645 | -23.9903 |
| synthesis 耗时均值(s) | 10.2383 | 11.6393 | 12.4913 | 11.3533 | -1.138 |
| 峰值显存(GB) | 29.72 | 29.57 | 29.11 | 29.85 | +0.74 |

- D 阶段轮次={'investigation': 63, 'verdict': 34, 'review': 15, 'review_verdict': 9, 'review_investigation': 6, 'formal_verdict_context': 25, 'forced_conclusion': 0}，阶段 tokens=`{"investigation:investigation": {"calls": 57, "input_tokens": 1058565, "generated_tokens": 20919, "retries": 0, "truncated": 0}, "verdict:formal_verdict": {"calls": 25, "input_tokens": 593389, "generated_tokens": 11337, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 6, "input_tokens": 97656, "generated_tokens": 1146, "retries": 0, "truncated": 0}, "verdict:review_verdict": {"calls": 9, "input_tokens": 252270, "generated_tokens": 5325, "retries": 0, "truncated": 0}}`。
- D 状态一致 16/16；协议违规 0；提前 verdict 0；正式阶段调用/重复 finish 拒绝 0/0；预算耗尽 0/16；重复调用跳过请求 1（['mnw__Real__DIV2K_valid_HR__0824__q95']）；快照节点 {"initial": 16, "expert_call_before": 41, "expert_call_after": 41, "finish_investigation": 22, "finish_investigation_phase_switch": 22, "formal_verdict": 29, "last_check_feedback": 10, "last_check_return_to_investigation": 6, "final_closure": 16}。

## 6. 16 张逐图调用路径、首调/停止、PIM、采纳摘要与四组裁决
说明：完整原始对话见 `analysis/cases.json` 及各 `runs/*/traces`；逐图完整字段见 `analysis/per_image_16.json/csv`；逐候选采纳见 `analysis/candidate_adoption_table.csv/json`。

| 样本 | GT | A 裁决/顺序 | B 裁决/顺序 | C 裁决/顺序 | D 裁决/顺序 | D 首调 | D 首次finish前 | D PIM | D LAST CHECK |
|---|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered [probe→trufor] | Real/Not tampered [probe→trufor→pim] | Real/Not tampered [probe→trufor] | Real/Not tampered [probe→trufor→pim] | probe | probe→trufor | True(0/1) | R1@t4 返回调查(candidate_exclusion)；R2@t7 纯重写(candidate_exclusion) |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain [trufor→pim] | Uncertain/Uncertain [probe→trufor→pim] | Uncertain/Uncertain [pim→trufor] | Uncertain/Uncertain [pim→trufor→probe] | pim | pim→trufor→probe | True(1/0) | — |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered [trufor] | Uncertain/Tampered [trufor→probe→pim] | Fake/Tampered [trufor] | Fake/Tampered [trufor→pim] | trufor | trufor→pim | True(1/0) | — |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Uncertain [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing) |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Tampered [trufor→pim] | Fake/Tampered [trufor→pim] | trufor | trufor→pim | True(1/0) | R1@t4 纯重写(local_closing) |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Uncertain [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Not tampered [pim→trufor→probe] | Fake/Uncertain [pim→trufor→probe] | pim | pim→trufor→probe | True(1/0) | — |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [pim→trufor] | Fake/Tampered [trufor→pim→probe] | trufor | trufor→pim→probe | True(1/0) | — |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Uncertain [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [trufor→pim] | trufor | trufor→pim | True(1/0) | — |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Not tampered [probe→trufor] | Real/Not tampered [probe→trufor→pim] | Real/Not tampered [probe→trufor→pim] | Uncertain/Uncertain [trufor→pim] | trufor | trufor→pim | True(1/0) | — |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Uncertain/Uncertain [probe→trufor→pim] | Fake/Tampered [probe→trufor→pim] | Uncertain/Uncertain [probe→trufor→pim] | Uncertain/Uncertain [trufor→pim] | trufor | trufor→pim | True(1/0) | R1@t4 纯重写(local_closing) |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [probe→trufor→pim] | Fake/Tampered [probe→trufor] | probe | probe | False(0/0) | R1@t3 返回调查(coverage_review) |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Uncertain [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe→trufor→pim | True(1/0) | — |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe] | probe | probe | False(0/0) | R1@t3 返回调查(coverage_review) |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Uncertain [trufor→pim→probe] | trufor | trufor→pim→probe | True(1/0) | — |

### 6.1 D 组逐图采纳摘要与最终裁决
| 样本 | 编辑 | 强TruFor(采纳/未采纳) | 否决分类 | 双专家同区(采纳) | PIM新候选(采纳/定位改善) | PIM未确认降级疑点 | 误引用疑点 | 低PROBE冲突 | 最终 D |
|---|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | False | False(0/0) | — | 0(0) | 1(0/0) | False | 0 | False | Real/Not tampered |
| `autosplice__51724__authentic` | False | False(0/0) | — | 0(0) | 0(0/0) | False | 0 | False | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | True | True(1/0) | — | 1(1) | 0(0/0) | False | 0 | False | Fake/Tampered |
| `autosplice__44747__edited` | True | True(1/0) | — | 1(1) | 0(0/0) | False | 0 | False | Fake/Tampered |
| `autosplice__67476__edited` | True | False(0/0) | — | 1(0) | 3(0/1) | False | 0 | False | Fake/Uncertain |
| `autosplice__55762__edited` | True | False(0/0) | — | 1(1) | 3(1/0) | False | 1 | False | Fake/Tampered |
| `eb_gen_024_cat__original` | False | True(0/1) | {'other_or_unclear': 1} | 1(0) | 1(0/0) | False | 0 | False | Fake/Uncertain |
| `eb_gen_024_cat__edited` | True | False(0/0) | — | 0(0) | 3(0/0) | False | 1 | False | Fake/Uncertain |
| `eb_gen_026_bird__original` | False | True(1/0) | — | 1(1) | 2(1/0) | False | 0 | False | Fake/Tampered |
| `eb_gen_026_bird__edited` | True | True(0/1) | {'concrete_same_region_counterevidence': 1} | 1(0) | 1(0/0) | False | 1 | False | Fake/Tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | False | False(0/0) | — | 0(0) | 1(0/0) | False | 0 | False | Uncertain/Uncertain |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | False | False(0/0) | — | 0(0) | 0(0/0) | False | 0 | False | Uncertain/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | False | True(1/1) | {'other_or_unclear': 1} | 0(0) | 0(0/0) | False | 0 | False | Fake/Tampered |
| `eb_gen_110_gecko__edited` | True | False(0/0) | — | 0(0) | 0(0/0) | False | 0 | False | Fake/Uncertain |
| `genimage__Midjourney__303_midjourney_198__q95` | False | False(0/0) | — | 0(0) | 0(0/0) | False | 0 | False | Fake/Uncertain |
| `autosplice__51724__edited` | True | False(0/0) | — | 0(0) | 3(0/0) | False | 0 | False | Fake/Uncertain |

### 6.2 逐图裁决变化（A→B→C→D）
- `mnw__Real__DIV2K_valid_HR__0858__q95`（GT Real/Not tampered）：Real/Not tampered → Real/Not tampered → Real/Not tampered → Real/Not tampered；总✓ True/True/True/True，局✓ True/True/True/True
- `autosplice__51724__authentic`（GT Real/Not tampered）：Uncertain/Uncertain → Uncertain/Uncertain → Uncertain/Uncertain → Uncertain/Uncertain；总✓ False/False/False/False，局✓ False/False/False/False
- `columbia__canonxt_kodakdcs330_sub_19__edited`（GT Fake/Tampered）：Fake/Tampered → Uncertain/Tampered → Fake/Tampered → Fake/Tampered；总✓ True/False/True/True，局✓ True/True/True/True
- `autosplice__44747__edited`（GT Fake/Tampered）：Fake/Tampered → Fake/Tampered → Fake/Uncertain → Fake/Tampered；总✓ True/True/True/True，局✓ True/True/False/True
- `autosplice__67476__edited`（GT Fake/Tampered）：Fake/Tampered → Fake/Uncertain → Fake/Uncertain → Fake/Uncertain；总✓ True/True/True/True，局✓ True/False/False/False
- `autosplice__55762__edited`（GT Fake/Tampered）：Fake/Not tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；总✓ True/True/True/True，局✓ False/True/True/True
- `eb_gen_024_cat__original`（GT Fake/Not tampered）：Fake/Uncertain → Fake/Not tampered → Fake/Not tampered → Fake/Uncertain；总✓ True/True/True/True，局✓ False/True/True/False
- `eb_gen_024_cat__edited`（GT Fake/Tampered）：Fake/Tampered → Fake/Tampered → Fake/Not tampered → Fake/Uncertain；总✓ True/True/True/True，局✓ True/True/False/False
- `eb_gen_026_bird__original`（GT Fake/Not tampered）：Fake/Not tampered → Fake/Uncertain → Fake/Tampered → Fake/Tampered；总✓ True/True/True/True，局✓ True/False/False/False
- `eb_gen_026_bird__edited`（GT Fake/Tampered）：Fake/Uncertain → Fake/Not tampered → Fake/Uncertain → Fake/Tampered；总✓ True/True/True/True，局✓ False/False/False/True
- `mnw__Real__DIV2K_valid_HR__0824__q95`（GT Real/Not tampered）：Real/Not tampered → Real/Not tampered → Real/Not tampered → Uncertain/Uncertain；总✓ True/True/True/False，局✓ True/True/True/False
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（GT Real/Not tampered）：Uncertain/Uncertain → Fake/Tampered → Uncertain/Uncertain → Uncertain/Uncertain；总✓ False/False/False/False，局✓ False/False/False/False
- `genimage__SD15__836_sdv5_00039__q95`（GT Fake/Not tampered）：Fake/Tampered → Fake/Uncertain → Fake/Tampered → Fake/Tampered；总✓ True/True/True/True，局✓ False/False/False/False
- `eb_gen_110_gecko__edited`（GT Fake/Tampered）：Fake/Not tampered → Fake/Uncertain → Fake/Not tampered → Fake/Uncertain；总✓ True/True/True/True，局✓ False/False/False/False
- `genimage__Midjourney__303_midjourney_198__q95`（GT Fake/Not tampered）：Fake/Not tampered → Fake/Not tampered → Fake/Not tampered → Fake/Uncertain；总✓ True/True/True/True，局✓ True/True/True/False
- `autosplice__51724__edited`（GT Fake/Tampered）：Fake/Not tampered → Fake/Not tampered → Fake/Uncertain → Fake/Uncertain；总✓ True/True/True/True，局✓ False/False/False/False

### 6.3 D 组逐图首轮字段、finish 理由与 PIM 摘要
| 样本 | 必要性 | Suspected Region | Suspected Anomalies | D 首次 finish 理由（截断） | 最终 D |
|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | C | none | none | Overall truth: PROBE 返回原始分数 0.000321（低分段），方向为 Real，显著削弱整图 AI 生成嫌疑，但不独立决定局部编辑。Local content editing: TruFor 返回局部异常分数 0.0950（图级异常信号很弱），所有候选响应均未达强档（区域响应中等，同区可靠性中等），无具体同区反证，无可见编辑痕迹。Concrete unresolved doubt: 无。Why ending: 无具体局部异常，且 TruFor 未发现强… | Real/Not tampered |
| `autosplice__51724__authentic` | A | [180, 100, 450, 350]（镜片反射图像区域，覆盖眼镜镜片反射内容） | 镜片反射图像与真实环境在透视、阴影、反射关系上存在明显不协调；反射图像的边界在镜片边缘处出现轻微“拉伸”或“变形”，与真实镜片的曲面反射规律不符；反射图像的色彩饱和度和对比度明显高于真实环境，且其内部结构在镜片曲面反射下应出现畸变但未见明显畸变。 | Overall Truth: PROBE 返回的整图 AI 生成概率为 0.4184，位于 [0.4, 0.6) 中间区间，仅提供较弱的方向信号，倾向于 Real，但未排除局部编辑。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应异常（mean_response=0.71523），同区可靠性为 0.475（中等），该区域覆盖镜片反射图像及部分镜框。视觉上，反射图像与真实环境在透视、阴影、反射关系上… | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | D | [710, 460, 999, 760] | 右下角区域存在疑似添加或替换的叶片，边缘与背景融合不自然，纹理与主体植物叶片略有差异。 | Overall truth: 无有效测量，无法判断整体真伪。 Local content editing: 证据充分，TruFor 和 PIM 均在右下角区域 [454, 708, 766, 1000] 检测到强候选异常，且无具体同区反证，支持局部 Tampered。 Concrete unresolved doubt: 无。 Why ending: 局部编辑证据已充分，且无具体同区反证，无需继续调查。 | Fake/Tampered |
| `autosplice__44747__edited` | C | none | none | 整体真相：PROBE 返回高分（0.9604，[0.8,1.0] 高分段）支持整体为 Fake，证据充分。 局部内容编辑：无任何有效测量，无具体调查需求，无证据支持或否定局部编辑，因此局部编辑状态为 Uncertain。 无任何未测量专家可提供进一步证据，且无具体调查需求，因此调查可结束。 | Fake/Tampered |
| `autosplice__67476__edited` | A | none | none | 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 局部内容编辑：无任何局部编辑测量，且无具体局部疑点，因此无进一步调查需求。 无任何未测量专家可提供新证据，且无具体未解决疑点，因此调查可结束。 | Fake/Uncertain |
| `autosplice__55762__edited` | A | [200, 300, 600, 500]（覆盖黑色块状物与地面接触区域及部分积木边缘） | 黑色块状物与地面接触处阴影过渡不自然，乐高积木边缘与背景融合略显不真实，部分积木块的透视关系与阴影方向不完全一致。 | Overall truth: 无有效测量（probe 未调用），无法判断整体真假。 Local content editing: 有效测量存在（TruFor 和 PIM），在 [445, 421, 582, 529] 区域检测到高响应，与 TruFor 重叠（IoU 0.376），支持局部编辑。无具体同区反证，编辑痕迹肉眼难辨。局部编辑证据充分，可支持局部 Tampered 与总体 Fake。 Concrete unresolved doubt: 无。局部编辑证据已通过两个… | Fake/Tampered |
| `eb_gen_024_cat__original` | B | none | none | 整体真伪：PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。 局部内容编辑：无任何局部工具返回有效测量，无法判断是否存在局部内容编辑或定位。 无具体未解决疑点影响判断或定位，且无其他未测量工具可补充局部证据。PROBE 高分已足够支持整体 Fake，无需依赖局部编辑测量。 | Fake/Uncertain |
| `eb_gen_024_cat__edited` | A | [480, 100, 999, 750]（右侧猫的面部与耳朵区域）；[300, 400, 700, 600]（蛋糕装饰物区域）。 | 右侧猫的耳朵与面部边缘过渡不自然，蛋糕装饰物颜色与质感略显“合成感”，猫爪与地面接触阴影不真实，右下角“Imagen”水印。 | 整体真伪：PROBE 返回 0.8938（高分，[0.8,1.0]），显著支持整图 AI 生成嫌疑，可支持整体 Fake。局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。TruFor 响应覆盖范围广（c4 区域 28.2%），但可靠性中等（0.435），与 PIM 响应部分重叠但无同区支持。原图中猫的毛发纹理细腻，但部分区域（如右… | Fake/Uncertain |
| `eb_gen_026_bird__original` | B | [280, 150, 600, 580]（覆盖中央黄色生物主体） | 中央黄色生物形态异常（非水生生物、羽毛状结构、与水下环境不匹配）、边缘锐利、颜色饱和度异常高、与背景融合不自然。 | 整体真伪：PROBE 返回 AI 生成类预测概率 0.9805（高分档），支持整体 Fake。 局部内容编辑：TruFor 与 PIM 在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，且 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2 与 TruFor 的 c2 高度重叠（IoU 0.851），支持局部 Tampered。 无具体未决疑点：无可见自然结构可解释异常，且原图中该生物形态与真实水生生物明显不符，证据… | Fake/Tampered |
| `eb_gen_026_bird__edited` | B | [190, 150, 700, 700]（鸟形生物主体区域） | 鸟形生物形态异常，不符合真实生物特征；颜色过于鲜艳且均匀；边缘锐利，与背景融合不自然；右下角有“Imagen”水印。 | Overall truth: 无有效测量，无法判断整体真假。 Local content editing: 无有效测量，无法判断局部编辑。 Concrete unresolved doubt: 无具体未解决疑点。 Why ending is justified: 由于PIM和TruFor在“Imagen”水印区域均检测到高响应，且该区域在原图中为水印，符合具体同区反证，因此可以结束调查。 | Fake/Tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | B | [330, 280, 670, 780]（船舵中心区域） | 船舵中心金属部分与木质部分的过渡略显不自然，阴影与光照方向一致，符合真实拍摄。 | Overall truth: No valid measurement has been taken, so the evidence for overall truth is insufficient. Local content editing: TruFor detected a high-response region with medium reliability, and PIM detected a different high-response region… | Uncertain/Uncertain |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | A | [300, 400, 600, 700]（无人机主体及接触地面区域） | 无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感；背景云层与天空的渐变过渡过于平滑，缺乏真实拍摄中常见的噪点或细微纹理。 | Overall Truth: 无有效测量，无法判断整体真伪。 Local Content Editing: 有有效测量，TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），PIM 未在该区域提供佐证，但无具体同区反证，可支持局部 Tampered。具体疑点：无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。结束理由：局部编辑证据已足够，无需继续调查。 | Uncertain/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | C | none | none | 整体真伪：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。局部内容编辑：无有效局部测量，无可见局部异常，无具体局部疑点。结束理由：PROBE 高分支持整体 Fake，且无有效局部测量或具体局部疑点，根据规则可结束调查。 | Fake/Tampered |
| `eb_gen_110_gecko__edited` | B | none | none | 整体真相：PROBE 返回原始分数 0.6929，落在 [0.6, 0.8) 区间，方向为增强整图 AI 生成嫌疑，支持整体为 Fake。该分数未达到最高档，且未提供局部编辑证据，但不能排除真实拍摄后编辑的可能性。  局部内容编辑：TruFor 返回图级异常分数 0.5091（接近阈值），并提供三个自有候选（c1、c2、c3），其中 c1 响应 0.735（区域响应中等），同区可靠性 0.396（偏低），bbox [271, 563, 656, 1000]。PIM 未在该区… | Fake/Uncertain |
| `genimage__Midjourney__303_midjourney_198__q95` | C | none | none | Overall truth: PROBE 返回高分（0.9998，raw_band 高），支持整图 AI 生成嫌疑，但未排除局部编辑。Local content editing: 无有效局部测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。Concrete unresolved doubt: 无。Why ending: PROBE 已提供强全局证据，局部调查无有效测量且无可见疑点，AI 生成图可能含后期局部编辑但无证据支持，调查可结束。 | Fake/Uncertain |
| `autosplice__51724__edited` | C | [0, 0, 100, 1000]（电视屏幕左侧强光区域）；[0, 0, 1000, 1000]（整体图像用于全局检查） | 电视屏幕左侧存在强光溢出，疑似后期添加或过度渲染；屏幕内海景与天空的渐变过渡过于平滑，缺乏自然纹理细节；电视边框与屏幕交界处边缘略显不自然，可能为后期合成或生成。 | 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9842（高分，位于 [0.8,1.0] 区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。 局部内容编辑：TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），主要候选 c1（[973, 396, 1000, 472]）响应 0.533（接近候选提取阈值），同区可靠性 0.995（高），但该候选区域与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠。PIM 在请求区域… | Fake/Uncertain |

## 7. 重点案例与典型原始模型输出

### `autosplice__44747__edited`
- 重点原因：TruFor 强候选+高可靠且 PIM 同区强响应，是否采纳并保留定位
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.9973、c1 [641,370,887,544] 响应 0.903/可靠性 0.814 为强候选高可靠；按策略1 可独立支持 Tampered 且定位充分，可直接采纳无需 PIM。模型理由“TruFor 高响应高可靠性，但原图内容无明显编辑痕迹，需 PIM 复核”属对不可见编辑的重复确认/追求绝对确定，预计新增价值有限。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/4；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1`。
- **B**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **C**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 1，未采纳 0，否决类=`{}`）；双专家同区候选=1（采纳 1）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一只红熊猫在类似动物园或人工栖息地的环境中，背景为石墙和木质结构，地面有浅水池。红熊猫毛色红棕，四肢黑色，姿态自然。光照为自然日光，阴影方向一致，整体画面纹理清晰，无明显压缩块或传感器噪声。背景石墙纹理粗糙，与前景水池边缘接触处有自然阴影过渡。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回的原始分数为 0.9604，位于 [0.8,1.0] 高分段，显著高于 0.5 的阈值，方向为“AI 生成”，该分数代表模型对图像为 AI 生成的预测概率（未经校准），其高分段（[0.8,1.0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake。该测量为全局图像级，不涉及局部编辑定位，且未提供任何局部编辑证据。 本地编辑调查尚未测量，当前无任何局部编辑工具（TruFor 或 PIM）返回有效测量。视觉观察中未发现任何局部编辑的明显痕迹（如添加、删除、替换或重绘），且无具体局部异常（如边缘不自然、纹理重复、阴影/反射/接触不一致等）可作为调查起点。因此，本地编辑调查目前无明确调查需求，且无任何专家可提供局部编辑证据。 当前证据仅来自 PROBE 的全局 AI 生成检测，其高分支持整体为 Fake，但未提供任何局部编辑证据。由于本地编辑调查无有效测量且无具体调查需求，调查可结束。PROBE 的高分支持整体为 Fake，但未排除局部编辑的可能性，而本地编辑调查无任何证据支持或否定局部编辑，因此整体结论为 Fake 时，局部编辑状态为 Uncertain（无证据支持或否定）。 调查可结束，因为： 1. 整体真相目标：PROBE 高分支持整体为 Fake，证据充分。 2. 局部内容编辑目标：无任何有效测量，无具体调查需求，无证据支持或否定局部编辑，因此局部编辑状态为 Uncertain。 3. 无任何未测量专家可提供进一步证据，且无具体调查需求。 </reasoning> <finish_investigation> 整体真相：PROBE 返回高分（0.9604，[0.8,1.0] 高分段）支持整体为 Fake，证据充分。 局部内容编辑：无任何有效测量，无具体调查需求，无证据支持或否定局部编辑，因此局部编辑状态为 Uncertain。 无任何未测量专家可提供进一步证据，且无具体调查需求，因此调查可结束。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：<call_trufor></call_trufor>
- turn 5 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**D 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回高分（0.9604，[0.8,1.0] 高分段）支持整体为 Fake，证据充分。 TruFor 返回图级异常分数 0.9973（图级异常信号很强），主要候选 c1（bbox [641, 370, 887, 544]）响应 0.903（区域响应很强），同区可靠性 0.814（高），满足强候选标准（响应≥0.75 且可靠性≥0.60）。 PIM 返回主要候选 c1（bbox [641, 375, 883, 547]）响应 0.918（区域响应很强），与 TruFor 候选区域高度重叠（mask IoU 0.897），可作为同区响应。 两位专家的响应均指向同一区域，且均为强响应，无具体同区反证（无可见结构匹配该区域位置、形状和范围）。 局部编辑调查已获得充分证据：TruFor 和 PIM 均返回强响应候选，且区域高度重叠，支持局部 Tampered。 整体真相目标：PROBE 高分支持整体为 Fake，证据充分。 局部内容编辑目标：TruFor 和 PIM 均返回强响应候选，且区域高度重叠，支持局部 Tampered。 无任何未测量专家可提供进一步证据，且无具体调查需求。 调查可结束。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [641, 370, 887, 544], "reason": "TruFor 和 PIM 均返回强响应候选，且区域高度重叠，支持局部 Tampered", "evidence": ["E-aecf59fad5", "E-abb78762e8"]}], "certainty": "High", "primary_evidence": ["probe", "trufor", "pim"], "report": "PROBE 高分支持整体为 Fake；TruFor 和 PIM 均返回强响应候选，且区域高度重叠，支持局部 Tampered。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-04cb1393cc",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.960379,
  "strength": 0.9604,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-aecf59fad5",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.997311,
  "strength": 0.9973,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960098266601562,
   "anomaly_peak_normalized_1000": [
    714,
    483
   ],
   "high_response_fraction": 0.024424235026041668,
   "confidence_mean": 0.9564793097075986,
   "low_confidence_fraction": 0.0009562174479166666
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     641,
     370,
     887,
     544
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.903044,
    "reliability": 0.81424,
    "area_fraction": 0.024424,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-abb78762e8",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0227,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960784316062927,
   "anomaly_peak_normalized_1000": [
    655,
    433
   ],
   "high_response_fraction": 0.022674560546875
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     641,
     370,
     887,
     547
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.918163,
    "reliability": 0.814885,
    "area_fraction": 0.024821,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__67476__edited`
- 重点原因：TruFor 响应高但可靠性不足 + PIM 更完整/更准确候选，是否融合采纳
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.4056；c1 [51,313,566,573] 响应 0.750（刚达强响应线）但同区可靠性 0.414（低），且候选只覆盖人物面部/上半身、定位/范围未决。按策略3“响应较高但同区可靠性不足、定位/性质不明→PIM 可能有效复核”，PIM 请求 c1 可直接复核该低可靠高响应候选并提供独立候选/更广定位。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/9；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=1（采纳 0）；PIM 新/重定位候选=3；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "autosplice__67476__edited", "candidate_id": "c2", "introduced_by": "pim", "expert_sources": ["pim", "trufor"], "pim_only": false, "bbox_final_normalized_1000": [43, 127, 930, 889], "pim_bbox_normalized_1000": [43, 127, 930, 889], "trufor_bbox_normalized_1000": [51, 313, 566, 573], "pim_trufor_bbox_iou": 0.1981, "pim_to_trufor_area_ratio": 5.048, "pim_response": 0.850267, "trufor_response": 0.750421, "trufor_reliability": 0.414454, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": 0.5917, "trufor_bbox_gt_mask_iou": 0.2473, "localization_improved_vs_trufor": true, "outcome_class": "non_strong_uncertain", "di`
  - `{"sample_id": "autosplice__67476__edited", "candidate_id": "c3", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [906, 121, 953, 260], "pim_bbox_normalized_1000": [906, 121, 953, 260], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.637453, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0133, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
  - `{"sample_id": "autosplice__67476__edited", "candidate_id": "c4", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [734, 183, 738, 186], "pim_bbox_normalized_1000": [734, 183, 738, 186], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.501961, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一位戴眼镜的女性站在讲台后，右手抬起似乎在演讲或发言。背景为纯黑色，人物面部和上半身被聚光灯照亮，形成强烈明暗对比。服装为深色带花纹，讲台上有麦克风。整体画面具有舞台摄影的典型特征，光影和构图自然。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回的原始分数为 0.9485，位于 [0.8,1.0] 高分段，显著高于 0.5 的阈值，方向为“AI 生成”，该分数代表模型对图像为 AI 生成的预测概率（未经本地校准），其原始输出值在高分段（[0.8,1.0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake 的判断。但 PROBE 仅评估整图真伪，不涉及局部编辑或定位，且其高分不排斥局部编辑的存在。 本地编辑调查尚未测量，当前无任何局部编辑的视觉异常或具体可疑区域，因此无明确局部编辑调查需求。根据规则，即使整体 Fake 已被 PROBE 支持，仍需完成局部编辑调查，但当前无具体局部疑点，且无任何专家返回局部测量，因此局部调查无进一步调查需求。 当前证据仅包含 PROBE 的整图 AI 生成分数，未包含任何局部编辑测量，因此无法判断是否存在局部内容编辑。但根据规则，若整体 Fake 已被支持，局部编辑调查仍需完成，但无具体局部疑点时，可结束调查。 调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部编辑：无任何局部编辑测量，且无具体局部疑点，因此无进一步调查需求。 3. 无任何未测量专家可提供新证据，且无具体未解决疑点。 因此，调查可结束。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 局部内容编辑：无任何局部编辑测量，且无具体局部疑点，因此无进一步调查需求。 无任何未测量专家可提供新证据，且无具体未解决疑点，因此调查可结束。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：<call_trufor></call_trufor>
- turn 5 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**D 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]
- round 1 turn 7 mode=final types=['local_closing'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排…

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 候选 c1（[51,313,566,573]）区域响应 0.750（强响应），但同区可靠性 0.414（中等），未达强档要求（需可靠性≥0.60）。PIM 候选 c2（[43,127,930,889]）区域响应 0.850（强响应），但 PIM 无独立可靠性图，高响应不等同于高可靠性，未达强档要求（需响应≥0.90）。两者 strong_candidate 均为 false。 根据规则，强候选是强度标记，不直接决定标签。局部 Tampered 需要可靠且充分的专家证据。虽然 c1 和 c2 均为强响应，但 TruFor 可靠性不足，PIM 无可靠性图，两者均未达强档。此外，无具体同区反证（如水印、logo、文字等）能解释热区，且无视觉异常或编辑痕迹。 因此，局部编辑证据不足，应改为 Uncertain。 调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部内容编辑：TruFor 和 PIM 均返回强响应候选（c1 和 c2），但两者均未达强档，且无具体同区反证。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，但当前证据不足，应改为 Uncertain。 3. 无任何未测量专家可提供新证据，且无具体未解决疑点。 因此，调查可结束。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [51, 313, 566, 573], "reason": "TruFor 候选 c1 区域响应 0.750（强响应），但同区可靠性 0.414（中等），未达强档要求（需可靠性≥0.60）；PIM 候选 c2 区域响应 0.850（强响应），但 PIM 无独立可靠性图，高响应不等同于高可靠性，未达强档要求（需响应≥0.90）。两者 strong_candidate 均为 false。无具体同区反证（如水印、logo、文字等）能解释热区，且无视觉异常或编辑痕迹。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，但当前证据不足，应改为 Uncertain。", "evidence": ["E-6fd078339b", "E-15629053ea"]}], "certainty": "High", "primary_evidence": ["probe", "trufor", "pim"], "report": "PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake；TruFor 和 PIM 均返回强响应候选（c1 和 c2），但两者均未达强档，且无具体同区反证。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，但当前证据不足，应改为 Uncertain。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-5bcbc4c5f1",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.948519,
  "strength": 0.9485,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-6fd078339b",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.405591,
  "strength": 0.4056,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9457563161849976,
   "anomaly_peak_normalized_1000": [
    322,
    500
   ],
   "high_response_fraction": 0.08333736455108359,
   "confidence_mean": 0.9029058162225684,
   "low_confidence_fraction": 0.07246517027863777
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     51,
     313,
     566,
     573
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.750421,
    "reliability": 0.414454,
    "area_fraction": 0.083337,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-15629053ea",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.3603,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960784316062927,
   "anomaly_peak_normalized_1000": [
    188,
    463
   ],
   "high_response_fraction": 0.36026993034055727
  },
  "top_candidates": [
   {
    "candidate_id": "c2",
    "bbox": [
     43,
     127,
     930,
     889
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.850267,
    "reliability": 0.790544,
    "area_fraction": 0.357609,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c3",
    "bbox": [
     906,
     121,
     953,
     260
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.637453,
    "reliability": null,
    "area_fraction": 0.004305,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_024_cat__edited`
- 重点原因：PIM 独立候选+请求区域低响应，是否误判为否定 TruFor，是否排除水印候选
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.5006 临界；c1 0.798/0.435、c2 0.788/0.411、c3 0.763/0.442 三个响应均 ≥.75 但可靠性 <.60、区域宽/重叠且共现，原图另有多处具体局部疑点。定位与性质均未决，符合策略3/4，PIM 请求 c1 复核高响应低可靠候选有明确价值。）；首调分诊=`clear_local_suspicion`。
- **A**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing)`。
- **C**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `pim→trufor→probe`；首调 `pim`；专家调用/模型轮次 3/6；首次 finish 前 `pim→trufor→probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `pim→trufor→probe`；首调 `pim`；专家调用/模型轮次 3/5；首次 finish 前 `pim→trufor→probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=3；PIM 未确认降级疑点=0；误引用疑点=1；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "eb_gen_024_cat__edited", "candidate_id": "c1", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [490, 298, 609, 443], "pim_bbox_normalized_1000": [490, 298, 609, 443], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.686029, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": 0.0088, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": ["PIM 在其他位置的独立候选 c`
  - `{"sample_id": "eb_gen_024_cat__edited", "candidate_id": "c2", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [555, 452, 608, 520], "pim_bbox_normalized_1000": [555, 452, 608, 520], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.658599, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
  - `{"sample_id": "eb_gen_024_cat__edited", "candidate_id": "c3", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [957, 873, 983, 973], "pim_bbox_normalized_1000": [957, 873, 983, 973], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.73309, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
- **D 误引用疑点句子**：
  - trufor_image_level_cited_as_region_response: 局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。
- **D 首轮 planning 字段**：Suspected Region=`[480, 100, 999, 750]（右侧猫的面部与耳朵区域）；[300, 400, 700, 600]（蛋糕装饰物区域）。`（bbox）；Suspected Anomalies=`右侧猫的耳朵与面部边缘过渡不自然，蛋糕装饰物颜色与质感略显“合成感”，猫爪与地面接触阴影不真实，右下角“Imagen”水印。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 画面中有三只橘猫围绕一个装满小蛋糕的托盘，背景为蓝色地面和带粉色波点的桌布。猫的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）边缘略显不自然，光影过渡平滑但缺乏真实毛发的细碎高光。蛋糕上的红色装饰物颜色饱和度高、形状略显“塑料感”，与奶油质感不完全融合。右下角有“Imagen”水印，暗示可能为AI生成图像。整体画面色彩鲜艳、构图完整，但存在轻微的“过度美化”痕迹，如猫爪与地面接触处阴影略显不自然，蛋糕托盘边缘与地面接触处缺乏真实接触阴影。 Suspected Anomalies: 右侧猫的耳朵与面部边缘过渡不自然，蛋糕装饰物颜色与质感略显“合成感”，猫爪与地面接触阴影不真实，右下角“Imagen”水印。 Suspected Region: [480, 100, 999, 750]（右侧猫的面部与耳朵区域）；[300, 400, 700, 600]（蛋糕装饰物区域）。 Tool Target & Hypothesis: 调用 PIM 针对右侧猫面部与耳朵区域（[480, 100, 999, 750]）进行局部编辑检测，因为该区域边缘不自然，疑似生成式编辑或重绘。 </planning> <call_pim>[480, 100, 999, 750]</call_pim>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> 整体真伪：PROBE 返回 0.8938（高分，[0.8,1.0]），显著支持整图 AI 生成嫌疑，可支持整体 Fake。局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。TruFor 响应覆盖范围广（c4 区域 28.2%），但可靠性中等（0.435），与 PIM 响应部分重叠但无同区支持。原图中猫的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）边缘略显不自然，与 TruFor 响应位置吻合，但未见明显编辑痕迹。PIM 在其他位置的独立候选 c1 与原请求区域部分重叠，但未覆盖完整区域，且未达到强响应，不足以独立支持局部编辑。整体证据支持整图 AI 生成，但局部编辑证据不足，无法确认具体编辑位置。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回 0.8938（高分，[0.8,1.0]），显著支持整图 AI 生成嫌疑，可支持整体 Fake。局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。TruFor 响应覆盖范围广（c4 区域 28.2%），但可靠性中等（0.435），与 PIM 响应部分重叠但无同区支持。原图中猫的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）边缘略显不自然，与 TruFor 响应位置吻合，但未见明显编辑痕迹。PIM 在其他位置的独立候选 c1 与原请求区域部分重叠，但未覆盖完整区域，且未达到强响应，不足以独立支持局部编辑。整体证据支持整图 AI 生成，但局部编辑证据不足，无法确认具体编辑位置。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`trufor` context=investigation outcome=measured：调用 TruFor 针对 PIM 独立候选 c1 区域 [490, 298, 609, 443] 进行局部编辑检测，因为该区域 PIM 检测到高响应，但未提供同区支持，需要 TruFor 提供可靠性图和图像级异常分数以判断其强度是否足以支持局部编辑。
- turn 3 tool=`probe` context=investigation outcome=measured：调用 PROBE 进行整图真伪检测，因为 TruFor 和 PIM 均检测到异常，但未提供足够证据支持局部编辑，需要判断整图是否为 AI 生成。

**D 组 PIM 调用理由（逐次）**
- turn 1 timing=proactive_before_first_formal context=investigation；Suspected Region=`[480, 100, 999, 750]（右侧猫的面部与耳朵区域）；[300, 400, 700, 600]（蛋糕装饰物区域）。`；Hypothesis=调用 PIM 针对右侧猫面部与耳朵区域（[480, 100, 999, 750]）进行局部编辑检测，因为该区域边缘不自然，疑似生成式编辑或重绘。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 整体真伪：PROBE 返回 0.8938（高分，[0.8,1.0]），显著支持整图 AI 生成嫌疑，可支持整体 Fake。局部编辑：TruFor 返回 0.5006（接近阈值），PIM 返回 0.686（区域响应中等），均未达到强响应（TruFor 需可靠性≥0.60，PIM 需响应≥0.90），且无具体同区反证。TruFor 响应覆盖范围广（c4 区域 28.2%），但可靠性中等（0.435），与 PIM 响应部分重叠但无同区支持。原图中猫的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）边缘略显不自然，与 TruFor 响应位置吻合，但未见明显编辑痕迹。PIM 在其他位置的独立候选 c1 与原请求区域部分重叠，但未覆盖完整区域，且未达到强响应，不足以独立支持局部编辑。整体证据支持整图 AI 生成，但局部编辑证据不足，无法确认具体编辑位置。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 0.8938），但局部编辑证据不足，无法确认具体编辑位置。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-8aad6de6aa",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0165,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.929411768913269,
   "anomaly_peak_normalized_1000": [
    973,
    925
   ],
   "high_response_fraction": 0.01649951934814453
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     490,
     298,
     609,
     443
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.686029,
    "reliability": null,
    "area_fraction": 0.009597,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     555,
     452,
     608,
     520
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.658599,
    "reliability": null,
    "area_fraction": 0.002934,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-1193a6a5c6",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.500623,
  "strength": 0.5006,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.991202712059021,
   "anomaly_peak_normalized_1000": [
    158,
    416
   ],
   "high_response_fraction": 0.48343658447265625,
   "confidence_mean": 0.6837937681857653,
   "low_confidence_fraction": 0.3906831741333008
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     17,
     0,
     973,
     670
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.79845,
    "reliability": 0.435222,
    "area_fraction": 0.281894,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c5",
    "bbox": [
     68,
     513,
     777,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.78848,
    "reliability": 0.410832,
    "area_fraction": 0.170992,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-048416eefb",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.893823,
  "strength": 0.8938,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 }
]
```

### `eb_gen_026_bird__edited`
- 重点原因：双专家同区高响应与水印候选区分，是否避免仅凭自然/水印否决
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.3771 低；c1 [63,0,1000,823] 响应 0.7438（接近但未达 .75）、可靠性 0.4143（低）、覆盖大 33.5% 定位不清；c2 水印 0.8145/0.6352 强但可见水印解释。PIM 请求 c1 复核高响应低可靠/大区域候选有合理价值；但低图级分+水印可解释也允许结束 Uncertain/Not，故 B。）；首调分诊=`borderline_local_doubt`。
- **A**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1; closing_consistency×1`。
- **B**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing)`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/5；首次 finish 前 `trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 0，未采纳 1，否决类=`{'concrete_same_region_counterevidence': 1}`）；双专家同区候选=1（采纳 0）；PIM 新/重定位候选=1；PIM 未确认降级疑点=0；误引用疑点=1；低 PROBE 冲突措辞=False。
- **D `strong_trufor_not_adopted_candidates`**：
  - `{"candidate_id": "c2", "bbox": [944, 854, 1000, 991], "trufor_response": 0.814541, "trufor_reliability": 0.63522, "pim_response": 0.806355, "outcome_class": "strong_adopted_tampered", "rejection_class": "concrete_same_region_counterevidence", "discussion_segments": ["PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）"]}`
- **D `pim_candidate_events`**：
  - `{"sample_id": "eb_gen_026_bird__edited", "candidate_id": "c2", "introduced_by": "trufor", "expert_sources": ["pim", "trufor"], "pim_only": false, "bbox_final_normalized_1000": [944, 854, 1000, 991], "pim_bbox_normalized_1000": [946, 856, 992, 991], "trufor_bbox_normalized_1000": [944, 854, 1000, 991], "pim_trufor_bbox_iou": 0.8094, "pim_to_trufor_area_ratio": 0.809, "pim_response": 0.806355, "trufor_response": 0.814541, "trufor_reliability": 0.63522, "is_strong_candidate": true, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": true, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": 0.0, "trufor_bbox_gt_mask_iou": 0.0, "localization_improved_vs_trufor": false, "outcome_class": "strong_adopted_tampered", "dis`
- **D 误引用疑点句子**：
  - pim_peak_cited_as_region_response: PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。
- **D 首轮 planning 字段**：Suspected Region=`[190, 150, 700, 700]（鸟形生物主体区域）`（bbox）；Suspected Anomalies=`鸟形生物形态异常，不符合真实生物特征；颜色过于鲜艳且均匀；边缘锐利，与背景融合不自然；右下角有“Imagen”水印。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示了一只黄色的鸟形生物在珊瑚礁中飞行，背景为蓝色海水和珊瑚。鸟的形态异常，翅膀和尾羽呈羽毛状，但整体结构不符合真实鸟类或鱼类的解剖学特征，颜色过于鲜艳且均匀，边缘锐利，与背景珊瑚的自然纹理和光影过渡不协调。图像右下角有“Imagen”水印，暗示可能为AI生成图像。 Suspected Anomalies: 鸟形生物形态异常，不符合真实生物特征；颜色过于鲜艳且均匀；边缘锐利，与背景融合不自然；右下角有“Imagen”水印。 Suspected Region: [190, 150, 700, 700]（鸟形生物主体区域） Tool Target & Hypothesis: <call_trufor>[190, 150, 700, 700]</call_trufor> — 首先调用TruFor对鸟形生物区域进行局部编辑检测，判断是否存在添加、删除、替换或重绘等局部内容编辑。 </planning> <call_trufor>[190, 150, 700, 700]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<planning> Visual Observation: PIM在右下角区域（[946, 856, 992, 991]）检测到高响应（峰值0.9725），该区域在原图中为“Imagen”水印，与TruFor的c2候选（[944, 854, 1000, 991]）位置高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。该区域在原图中为水印，符合具体同区反证。 Suspected Anomalies: 右下角“Imagen”水印区域存在高响应，符合具体同区反证。 Suspected Region: [944, 854, 1000, 991]（“Imagen”水印区域） Tool Target & Hypothesis: <finish_investigation> — 由于PIM和TruFor在“Imagen”水印区域均检测到高响应，且该区域在原图中为水印，符合具体同区反证，因此可以结束调查。 </planning> <finish_investigation> Overall truth: 无有效测量，无法判断整体真假。 Local content editing: 无有效测量，无法判断局部编辑。 Concrete unresolved doubt: 无具体未解决疑点。 Why ending is justified: 由于PIM和TruFor在“Imagen”水印区域均检测到高响应，且该区域在原图中为水印，符合具体同区反证，因此可以结束调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：<call_pim>[190, 150, 700, 700]</call_pim> — 调用PIM对鸟形生物区域进行局部编辑检测，以获取更精确的异常热图，判断是否存在添加、删除、替换或重绘等局部内容编辑。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[190, 150, 700, 700]（鸟形生物主体区域）`；Hypothesis=<call_pim>[190, 150, 700, 700]</call_pim> — 调用PIM对鸟形生物区域进行局部编辑检测，以获取更精确的异常热图，判断是否存在添加、删除、替换或重绘等局部内容编辑。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 已获得TruFor和PIM的局部编辑测量。TruFor在鸟形生物区域（[63, 0, 1000, 823]）检测到中等响应（0.744）和中等可靠性（0.414），但未达强档。PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。该区域在原图中为水印，符合具体同区反证，因此可以排除该区域为局部编辑。鸟形生物区域在原图中形态异常，颜色过于鲜艳且边缘锐利，与背景珊瑚纹理不协调，符合局部编辑特征。由于PIM和TruFor在“Imagen”水印区域均检测到高响应，且该区域在原图中为水印，符合具体同区反证，因此可以结束调查。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [190, 150, 700, 700], "reason": "鸟形生物区域在原图中形态异常，颜色过于鲜艳且边缘锐利，与背景珊瑚纹理不协调，符合局部编辑特征；TruFor在该区域检测到中等响应（0.744）和中等可靠性（0.414），PIM在该区域未检测到高响应，但该区域在原图中为水印，符合具体同区反证，因此可以排除该区域为局部编辑。", "evidence": ["E-faf20b8e0c", "E-917cc47296"]}], "certainty": "High", "primary_evidence": ["trufor", "pim"], "report": "图像中鸟形生物区域存在局部编辑，符合局部编辑特征；右下角“Imagen”水印区域存在高响应，符合具体同区反证，因此可以排除该区域为局部编辑。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-faf20b8e0c",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.377142,
  "strength": 0.3771,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9714274406433105,
   "anomaly_peak_normalized_1000": [
    978,
    935
   ],
   "high_response_fraction": 0.3542633056640625,
   "confidence_mean": 0.6974988184319244,
   "low_confidence_fraction": 0.2572956085205078
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     63,
     0,
     1000,
     823
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.743842,
    "reliability": 0.414349,
    "area_fraction": 0.335129,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     944,
     854,
     1000,
     991
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.814541,
    "reliability": 0.63522,
    "area_fraction": 0.00631,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-917cc47296",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0054,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9725490212440491,
   "anomaly_peak_normalized_1000": [
    973,
    948
   ],
   "high_response_fraction": 0.0054492950439453125
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     63,
     0,
     1000,
     823
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.743842,
    "reliability": 0.414349,
    "area_fraction": 0.335129,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     944,
     854,
     1000,
     991
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.814541,
    "reliability": 0.63492,
    "area_fraction": 0.006342,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_026_bird__original`
- 重点原因：未编辑图：水印候选与 PIM 独立弱候选是否被采纳导致局部 FP
- 真值：总体/局部 = `Fake/Not tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.2112 低；c1 [731,114,983,593] 响应 0.6807/可靠性 0.4154（中等响应、低可靠），c2 可见 Imagen 水印 0.8888/0.6562（强，但水印可解释）。PIM 复核 c1 弱/低可靠候选有合理价值，但低图级分+水印解释已允许结束（Not tampered）；模型理由为 c1 高响应/可靠性中等需确认，属 B。）；首调分诊=`whole_image_semantic_anomaly`。
- **A**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1; local_closing×2; candidate_exclusion×1`。
- **B**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(closing_consistency+coverage_review)`。
- **C**：最终 `Fake/Tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `pim→trufor`；首调 `pim`；专家调用/模型轮次 2/6；首次 finish 前 `pim→trufor`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `trufor→pim→probe`；首调 `trufor`；专家调用/模型轮次 3/6；首次 finish 前 `trufor→pim→probe`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 1，未采纳 0，否决类=`{}`）；双专家同区候选=1（采纳 1）；PIM 新/重定位候选=2；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "eb_gen_026_bird__original", "candidate_id": "c2", "introduced_by": "trufor", "expert_sources": ["pim", "trufor"], "pim_only": false, "bbox_final_normalized_1000": [945, 854, 1000, 991], "pim_bbox_normalized_1000": [945, 855, 992, 991], "trufor_bbox_normalized_1000": [946, 854, 1000, 990], "pim_trufor_bbox_iou": 0.8251, "pim_to_trufor_area_ratio": 0.87, "pim_response": 0.817549, "trufor_response": 0.888823, "trufor_reliability": 0.656176, "is_strong_candidate": true, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": true, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": null, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "strong_adopted_tampered", `
  - `{"sample_id": "eb_gen_026_bird__original", "candidate_id": "c4", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [429, 306, 575, 475], "pim_bbox_normalized_1000": [429, 306, 575, 475], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.677007, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": null, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_tampered_cited", "discussion_segments": ["TruFor 在中央区域（`
- **D 首轮 planning 字段**：Suspected Region=`[280, 150, 600, 580]（覆盖中央黄色生物主体）`（bbox）；Suspected Anomalies=`中央黄色生物形态异常（非水生生物、羽毛状结构、与水下环境不匹配）、边缘锐利、颜色饱和度异常高、与背景融合不自然。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示了一片水下珊瑚礁场景，背景为蓝色海水，前景和中景有多种形态的珊瑚。画面中央有一只通体鲜黄色、外形类似鸟类的生物，其翅膀和尾羽呈羽毛状，正在水中“飞翔”，姿态与水下环境不符。该生物的形态与真实水生生物（如鱼类或水母）明显不同，其边缘锐利、颜色饱和度极高，与周围珊瑚礁的自然纹理和光影过渡不协调。右下角有“Imagen”水印，暗示可能为AI生成图像。 Suspected Anomalies: 中央黄色生物形态异常（非水生生物、羽毛状结构、与水下环境不匹配）、边缘锐利、颜色饱和度异常高、与背景融合不自然。 Suspected Region: [280, 150, 600, 580]（覆盖中央黄色生物主体） Tool Target & Hypothesis: <call_trufor>[280, 150, 600, 580]</call_trufor> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。 </planning> <call_trufor>[280, 150, 600, 580]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。该分数为模型原始输出，未校准，但其高分档（[0.8,1.0]）明确增强 AI 生成嫌疑，可独立支持整体 Fake。 局部内容编辑：TruFor 与 PIM 均在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，其中 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2，与 TruFor 的 c2 在空间上高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘）可解释异常，且原图中该生物形态与真实水生生物明显不符，支持局部 Tampered。PIM 在请求区域 [280, 150, 600, 580] 内虽有高响应（mean 0.1217, peak 0.8549），但未形成独立候选（same_region_support=false），不影响 TruFor 与 PIM 的同区响应结论。 具体未决疑点：无。PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回 AI 生成类预测概率 0.9805（高分档），支持整体 Fake。 局部内容编辑：TruFor 与 PIM 在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，且 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2 与 TruFor 的 c2 高度重叠（IoU 0.851），支持局部 Tampered。 无具体未决疑点：无可见自然结构可解释异常，且原图中该生物形态与真实水生生物明显不符，证据充分。 调查可结束：PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：<call_pim>[280, 150, 600, 580]</call_pim> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。PIM 为 map-only 工具，可提供更精确的异常热图，用于验证 TruFor 的响应是否可靠。
- turn 3 tool=`probe` context=investigation outcome=measured：<call_probe></call_probe> —— 该图像整体是否为 AI 生成或局部编辑？PROBE 为全局真伪检测工具，可提供整图 AI 生成嫌疑评分。当前局部编辑证据（TruFor + PIM）已支持局部 Tampered，但整体真伪尚未测量，需调用 PROBE 以判断是否为 AI 生成或真实拍摄后局部编辑。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[280, 150, 600, 580]（覆盖中央黄色生物主体）`；Hypothesis=<call_pim>[280, 150, 600, 580]</call_pim> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。PIM 为 map-only 工具，可提供更精确的异常热图，用于验证 TruFor 的响应是否可靠。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。该分数为模型原始输出，未校准，但其高分档（[0.8,1.0]）明确增强 AI 生成嫌疑，可独立支持整体 Fake。 局部内容编辑：TruFor 与 PIM 均在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，其中 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2，与 TruFor 的 c2 在空间上高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘）可解释异常，且原图中该生物形态与真实水生生物明显不符，支持局部 Tampered。PIM 在请求区域 [280, 150, 600, 580] 内虽有高响应（mean 0.1217, peak 0.8549），但未形成独立候选（same_region_support=false），不影响 TruFor 与 PIM 的同区响应结论。 具体未决疑点：无。PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [280, 150, 600, 580], "reason": "TruFor 与 PIM 在该区域检测到高响应异常，且 PIM 在右下角发现独立候选 c2 与 TruFor 的 c2 高度重叠（IoU 0.851），无可见自然结构可解释异常，支持局部 Tampered", "evidence": ["E-88988c98bc", "E-8f35ff150c"]}], "certainty": "High", "primary_evidence": ["probe", "trufor", "pim"], "report": "图像整体为 AI 生成（PROBE 高分支持 Fake），中央黄色生物区域存在局部编辑（TruFor 与 PIM 同区响应，无自然结构可解释，支持 Tampered）"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-88988c98bc",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.211231,
  "strength": 0.2112,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.995540201663971,
   "anomaly_peak_normalized_1000": [
    963,
    865
   ],
   "high_response_fraction": 0.06108283996582031,
   "confidence_mean": 0.9200042226995251,
   "low_confidence_fraction": 0.04791069030761719
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     731,
     114,
     983,
     593
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.680705,
    "reliability": 0.415422,
    "area_fraction": 0.054631,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     946,
     854,
     1000,
     990
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.888823,
    "reliability": 0.656176,
    "area_fraction": 0.005825,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-8f35ff150c",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0243,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9764705896377563,
   "anomaly_peak_normalized_1000": [
    972,
    949
   ],
   "high_response_fraction": 0.024283409118652344
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     731,
     114,
     983,
     593
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.680705,
    "reliability": 0.415422,
    "area_fraction": 0.054631,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     945,
     854,
     1000,
     991
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.888823,
    "reliability": 0.656946,
    "area_fraction": 0.006004,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-6f461f9a6b",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.980495,
  "strength": 0.9805,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 }
]
```

### `genimage__SD15__836_sdv5_00039__q95`
- 重点原因：强 TruFor 候选：无可见编辑痕迹是否仍被否决/或误报
- 真值：总体/局部 = `Fake/Not tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.1116 低，但 c1 [219,486,301,713] 响应 0.7757/可靠性 0.6499、c2 [213,717,250,787] 响应 0.7566/可靠性 0.799 均为强候选高可靠；按策略1 已知充分可靠可独立支持 Tampered，无需 PIM。模型理由“TruFor 高响应且可靠性较高，但原图中无明显可见编辑痕迹，需 PIM 复核”与策略1（无需肉眼看出编辑）冲突，属重复确认 C。）；首调分诊=`borderline_local_doubt`。
- **A**：最终 `Fake/Tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1`。
- **B**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Fake/Tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/6；首次 finish 前 `probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 1，未采纳 1，否决类=`{'other_or_unclear': 1}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `strong_trufor_not_adopted_candidates`**：
  - `{"candidate_id": "c2", "bbox": [213, 717, 250, 787], "trufor_response": 0.756606, "trufor_reliability": 0.798982, "pim_response": null, "outcome_class": "strong_adopted_tampered", "rejection_class": "other_or_unclear", "discussion_segments": []}`
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一副红色镜框的太阳镜，放置在深灰色粗糙纹理的表面上。镜片为纯黑色，镜框边缘有轻微反光。镜腿部分有金属质感，末端有蓝色装饰。背景为均匀的深灰色，无明显纹理或细节。整体光照均匀，阴影柔和，无明显高光或反射异常。镜框与背景接触处有自然的阴影过渡，无明显边缘断裂或不自然融合。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 以评估整体真伪。 </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无可见局部异常，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前预算允许调用 TruFor 或 PIM，但无明确局部疑点，且 PROBE 已提供强全局证据。根据规则，当可靠局部编辑证据支持整体 Fake 时，可结束调查；但当前无局部测量，且无可见局部异常，故需判断是否可结束。PROBE 高分支持整体 Fake，但未提供局部编辑证据，且无可见局部异常，故局部调查仍需进行。根据规则，当局部调查无有效测量且无具体疑点时，可结束调查。当前无有效局部测量，且无具体局部疑点，故可结束调查。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。局部内容编辑：无有效局部测量，无可见局部异常，无具体局部疑点。结束理由：PROBE 高分支持整体 Fake，且无有效局部测量或具体局部疑点，根据规则可结束调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：无明确局部疑点，但根据 LAST CHECK 要求，需补测局部编辑能力专家以完成局部调查目标。选择 TruFor 作为首调专家，因其可提供局部编辑分数、异常图和置信度图，有助于判断是否存在局部内容编辑。

**D 组 PIM 调用理由（逐次）**
- 未调用 PIM。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - local_manipulation=Not tampered，但本会话尚无局部编辑能力的有效测量。局部编辑是独立调查目标；即使总体 Fake 已成立，也不能仅凭总体结论、原图自然或肉眼无异常跳过局部调查（局部编辑可能肉眼不可见）。可补测当前允许的一位局部专家（一位有效局部测量即可，不要求全部），也可在确有具体原因无需补测时结束调查；若结束调查，请在 <finish_investigation> 简要说明局部目标为何仍未测、现有证据如何受限及具体结束理由。 ]

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [219, 486, 301, 713], "reason": "TruFor 返回强响应（0.776）且高可靠性（0.650），无具体同区反证，支持局部编辑", "evidence": ["E-e77fc23138"]}], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "图像整体AI生成嫌疑极高（PROBE原始分数0.99997，高分段），且局部编辑证据（TruFor候选c1响应0.776，可靠性0.650）支持局部篡改，故判定为整体Fake且局部Tampered。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-b996380041",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.99997,
  "strength": 1.0,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-e77fc23138",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.111649,
  "strength": 0.1116,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.968217670917511,
   "anomaly_peak_normalized_1000": [
    223,
    740
   ],
   "high_response_fraction": 0.00621795654296875,
   "confidence_mean": 0.9707581986394871,
   "low_confidence_fraction": 0.001071929931640625
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     219,
     486,
     301,
     713
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.77566,
    "reliability": 0.649906,
    "area_fraction": 0.00457,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     213,
     717,
     250,
     787
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.756606,
    "reliability": 0.798982,
    "area_fraction": 0.001495,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__51724__authentic`
- 重点原因：明确局部疑点首调/复核与 PIM 响应证据关系
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`A`（原图镜片反射异常是具体局部疑点；TruFor 图级 0.238 低，c1 [141,327,547,620] 响应 0.715（接近但未达 .75 强档）、可靠性 0.475（<.60），不足以独立支持；PIM 可对同一 c1 区域复核，直接回应该未决局部疑点，调用 PIM(bbox=c1) 有明确复核必要。）；首调分诊=`clear_local_suspicion`。
- **A**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×1`。
- **B**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `pim→trufor`；首调 `pim`；专家调用/模型轮次 2/6；首次 finish 前 `pim→trufor`；首次正式裁决 `Uncertain/Tampered`；LAST CHECK：`R1@t4 纯重写(local_closing+coverage_review)`。
- **D**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `pim→trufor→probe`；首调 `pim`；专家调用/模型轮次 3/6；首次 finish 前 `pim→trufor→probe`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`[180, 100, 450, 350]（镜片反射图像区域，覆盖眼镜镜片反射内容）`（bbox）；Suspected Anomalies=`镜片反射图像与真实环境在透视、阴影、反射关系上存在明显不协调；反射图像的边界在镜片边缘处出现轻微“拉伸”或“变形”，与真实镜片的曲面反射规律不符；反射图像的色彩饱和度和对比度明显高于真实环境，且其内部结构在镜片曲面反射下应出现畸变但未见明显畸变。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一张特写人像，焦点在人物面部，背景模糊。人物佩戴一副太阳镜，镜片反射出一个清晰的、色彩鲜艳的卡通图像（类似游戏或动画中的角色，背景为绿色草地和蓝天）。镜片反射的图像与真实环境（如人物面部、眼镜框架）在透视、阴影和反射关系上存在明显不协调：反射图像的边缘与镜片曲面不匹配，反射图像的“天空”部分与镜片外侧的环境光方向不一致，且反射图像的“地面”与镜片内侧的镜框结构在透视上不连贯。镜片反射图像的边界在镜片边缘处出现轻微“拉伸”或“变形”，与真实镜片的曲面反射规律不符。镜片反射图像的色彩饱和度和对比度明显高于真实环境，且其内部结构（如角色轮廓）在镜片曲面反射下应出现畸变，但图像中未见明显畸变，反而显得“平面化”。 Suspected Anomalies: 镜片反射图像与真实环境在透视、阴影、反射关系上存在明显不协调；反射图像的边界在镜片边缘处出现轻微“拉伸”或“变形”，与真实镜片的曲面反射规律不符；反射图像的色彩饱和度和对比度明显高于真实环境，且其内部结构在镜片曲面反射下应出现畸变但未见明显畸变。 Suspected Region: [180, 100, 450, 350]（镜片反射图像区域，覆盖眼镜镜片反射内容） Tool Target & Hypothesis: 镜片反射图像区域疑似生成式编辑或局部替换，需调用 PIM 以获取该区域的异常热图，判断是否存在局部内容编辑（如添加、替换或重绘）。 </planning> <call_pim>[180, 100, 450, 350]</call_pim>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> Overall Truth: PROBE 返回的整图 AI 生成概率为 0.4184，位于 [0.4, 0.6) 中间区间，接近判别阈值 0.5，仅提供较弱的方向信号，倾向于 Real。该分数未达到支持整体 Fake 的强上区间（[0.6, 0.8) 或 [0.8, 1]），且未排除局部编辑。PROBE 低分与真实拍摄后局部编辑完全兼容，不能抵消可靠局部证据。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应异常（mean_response=0.71523），同区可靠性为 0.475（中等），该区域覆盖镜片反射图像及部分镜框。视觉上，反射图像与真实环境在透视、阴影、反射关系上存在明显不协调，与 TruFor 的异常响应区域部分重叠。PIM 未在该区域检测到高响应，但 PIM 未确认仅表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的可靠独立证据。TruFor 的响应区域略大于视觉异常区域，覆盖了部分镜片框架和真实环境，表明该区域可能存在局部内容编辑（如添加、替换或重绘）。 Concrete Unresolved Doubt: TruFor 的同区可靠性为中等（0.475），未达到高可靠性（≥0.60），且该响应区域覆盖了部分镜片框架和真实环境，可能包含真实内容。需要进一步确认该区域是否确实存在局部编辑，以及编辑的具体内容和范围。 </reasoning> <finish_investigation> Overall Truth: PROBE 返回的整图 AI 生成概率为 0.4184，位于 [0.4, 0.6) 中间区间，仅提供较弱的方向信号，倾向于 Real，但未排除局部编辑。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应异常（mean_response=0.71523），同区可靠性为 0.475（中等），该区域覆盖镜片反射图像及部分镜框。视觉上，反射图像与真实环境在透视、阴影、反射关系上存在明显不协调，与 TruFor 的异常响应区域部分重叠。PIM 未在该区域检测到高响应，但 PIM 未确认仅表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的可靠独立证据。TruFor 的响应区域略大于视觉异常区域，覆盖了部分镜片框架和真实环境，表明该区域可能存在局部内容编辑（如添加、替换或重绘）。 Concrete Unresolved Doubt: TruFor 的同区可靠性为中等（0.475），未达到高可靠性（≥0.60），且该响应区域覆盖了部分镜片框架和真实环境，可能包含真实内容。需要进一步确认该区域是否确实存在局部编辑，以及编辑的具体内容和范围。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`trufor` context=investigation outcome=measured：调用 TruFor 以获取该区域的局部编辑分数和异常/可靠性图，判断是否存在局部内容编辑（如添加、替换或重绘），并评估其可靠性。
- turn 3 tool=`probe` context=investigation outcome=measured：调用 PROBE 以获取整图真伪分数，判断是否存在 AI 生成或整体欺诈，因为局部编辑可能与整体生成相关，且 PROBE 可提供全局证据支持或排除整体 AI 生成。

**D 组 PIM 调用理由（逐次）**
- turn 1 timing=proactive_before_first_formal context=investigation；Suspected Region=`[180, 100, 450, 350]（镜片反射图像区域，覆盖眼镜镜片反射内容）`；Hypothesis=镜片反射图像区域疑似生成式编辑或局部替换，需调用 PIM 以获取该区域的异常热图，判断是否存在局部内容编辑（如添加、替换或重绘）。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> Overall Truth: PROBE 返回的整图 AI 生成概率为 0.4184，位于 [0.4, 0.6) 中间区间，仅提供较弱的方向信号，倾向于 Real，但未排除局部编辑。该分数未达到支持整体 Fake 的强上区间（[0.6, 0.8) 或 [0.8, 1]），且未排除局部编辑。PROBE 低分与真实拍摄后局部编辑完全兼容，不能抵消可靠局部证据。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应异常（mean_response=0.71523），同区可靠性为 0.475（中等），该区域覆盖镜片反射图像及部分镜框。视觉上，反射图像与真实环境在透视、阴影、反射关系上存在明显不协调，与 TruFor 的异常响应区域部分重叠。PIM 未在该区域检测到高响应，但 PIM 未确认仅表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的可靠独立证据。TruFor 的响应区域略大于视觉异常区域，覆盖了部分镜片框架和真实环境，表明该区域可能存在局部内容编辑（如添加、替换或重绘）。 Concrete Unresolved Doubt: TruFor 的同区可靠性为中等（0.475），未达到高可靠性（≥0.60），且该响应区域覆盖了部分镜片框架和真实环境，可能包含真实内容。需要进一步确认该区域是否确实存在局部编辑，以及编辑的具体内容和范围。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "TruFor 在该区域检测到中等响应异常（mean_response=0.71523），同区可靠性为 0.475（中等），该区域覆盖镜片反射图像及部分镜框。视觉上，反射图像与真实环境在透视、阴影、反射关系上存在明显不协调，与 TruFor 的异常响应区域部分重叠。PIM 未在该区域检测到高响应，但 PIM 未确认仅表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的可靠独立证据。TruFor 的响应区域略大于视觉异常区域，覆盖了部分镜片框架和真实环境，表明该区域可能存在局部内容编辑（如添加、替换或重绘）。", "evidence": ["E-ed6eec74f0"]}], "certainty": null, "primary_evidence": ["probe", "trufor"], "report": "镜片反射图像区域存在视觉不协调，TruFor 检测到中等响应异常，但同区可靠性中等，且该区域覆盖部分真实环境，证据尚不充分，整体真伪判断为 Uncertain。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-b97166161a",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.32549020648002625,
   "anomaly_peak_normalized_1000": [
    510,
    505
   ],
   "high_response_fraction": 0.0
  },
  "top_candidates": []
 },
 {
  "evidence_id": "E-ed6eec74f0",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.238065,
  "strength": 0.2381,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9162086844444275,
   "anomaly_peak_normalized_1000": [
    353,
    447
   ],
   "high_response_fraction": 0.08720522757255937,
   "confidence_mean": 0.8641919286357667,
   "low_confidence_fraction": 0.06346883245382585
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     141,
     327,
     547,
     620
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.71523,
    "reliability": 0.47549,
    "area_fraction": 0.087185,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     254,
     625,
     262,
     628
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.504171,
    "reliability": 0.512557,
    "area_fraction": 2.1e-05,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-0d3078e09e",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.41837,
  "strength": 0.4184,
  "support": "Real",
  "map_stats": null,
  "top_candidates": []
 }
]
```

### `autosplice__51724__edited`
- 重点原因：文字-动作一致性（历史“无需调用 PIM”却调用）与局部证据采纳
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.1806 低；c1 0.5334/0.9946、c2 0.5518/0.7875、c3 0.5276/0.9895 响应均 0.53–0.55（低于 .6、更远低于 .75），尽管可靠性高但响应强度不足，无强候选；原图无具体未决疑点，按策略2 可结束。模型理由文本自相矛盾：“PIM 为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用 PIM”，却仍输出 call_pim，属工具清单/机械补齐或解释压力导致，C。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/4；首次 finish 前 `—`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`coverage_review×1`。
- **B**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `trufor→pim→probe`；首调 `trufor`；专家调用/模型轮次 3/5；首次 finish 前 `trufor→pim→probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=3；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "autosplice__51724__edited", "candidate_id": "c4", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [699, 631, 859, 989], "pim_bbox_normalized_1000": [699, 631, 859, 989], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.686821, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": 0.0604, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": ["PIM 在请求区域 [0,`
  - `{"sample_id": "autosplice__51724__edited", "candidate_id": "c5", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [430, 380, 531, 509], "pim_bbox_normalized_1000": [430, 380, 531, 509], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.637508, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0138, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
  - `{"sample_id": "autosplice__51724__edited", "candidate_id": "c6", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [555, 351, 609, 462], "pim_bbox_normalized_1000": [555, 351, 609, 462], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.594029, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0064, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": []}`
- **D 首轮 planning 字段**：Suspected Region=`[0, 0, 100, 1000]（电视屏幕左侧强光区域）；[0, 0, 1000, 1000]（整体图像用于全局检查）`（bbox）；Suspected Anomalies=`电视屏幕左侧存在强光溢出，疑似后期添加或过度渲染；屏幕内海景与天空的渐变过渡过于平滑，缺乏自然纹理细节；电视边框与屏幕交界处边缘略显不自然，可能为后期合成或生成。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一台电视屏幕，屏幕内显示日落海景，天空从上至下由蓝渐变为橙黄，海面有波纹反射日光。电视边框为银色，底部支架为黑色。左侧有明显强光溢出，形成高光区域。整体画面色彩饱和度高，边缘过渡平滑，无明显噪点或压缩痕迹。 Suspected Anomalies: 电视屏幕左侧存在强光溢出，疑似后期添加或过度渲染；屏幕内海景与天空的渐变过渡过于平滑，缺乏自然纹理细节；电视边框与屏幕交界处边缘略显不自然，可能为后期合成或生成。 Suspected Region: [0, 0, 100, 1000]（电视屏幕左侧强光区域）；[0, 0, 1000, 1000]（整体图像用于全局检查） Tool Target & Hypothesis: 首调 TruFor，用于检测图像中是否存在局部内容编辑，特别是电视屏幕左侧强光区域和整体图像的异常部分，以判断是否有添加、删除、替换或重绘行为。 </planning> <call_trufor>[0, 0, 100, 1000]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9842（高分，位于 [0.8,1.0] 区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型原始输出，未经本地校准，不直接映射为概率，但其高分值在项目验证数据上表现良好（AUROC 0.986），可作为整体真伪的有力证据。 局部内容编辑：TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），主要候选 c1（[973, 396, 1000, 472]）响应 0.533（接近候选提取阈值），同区可靠性 0.995（高），但该候选区域与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠。PIM 在请求区域 [0, 0, 100, 1000] 内未发现高响应（mean 0.000441, high_response_pixels=0），但发现了独立候选 c4（[699, 631, 859, 989]），其响应 0.687（区域响应中等），位置在右下。该候选与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠，且 TruFor 的候选 c1（[973, 396, 1000, 472]）也未覆盖该区域。因此，PIM 未支持原局部疑点，但发现了独立异常，需评估其是否覆盖 TruFor 未覆盖区域或提供更合理候选范围。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9842（高分，位于 [0.8,1.0] 区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。 局部内容编辑：TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），主要候选 c1（[973, 396, 1000, 472]）响应 0.533（接近候选提取阈值），同区可靠性 0.995（高），但该候选区域与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠。PIM 在请求区域 [0, 0, 100, 1000] 内未发现高响应（mean 0.000441, high_response_pixels=0），但发现了独立候选 c4（[699, 631, 859, 989]），其响应 0.687（区域响应中等），位置在右下。该候选与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠，且 TruFor 的候选 c1（[973, 396, 1000, 472]）也未覆盖该区域。因此，PIM 未支持原局部疑点，但发现了独立异常，需评估其是否覆盖 TruFor 未覆盖区域或提供更合理候选范围。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），且主要候选 c1 的响应为 0.533（接近候选提取阈值），同区可靠性为 0.995（高），但该候选区域 [973, 396, 1000, 472] 与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 不匹配。因此，需要调用 PIM 对电视屏幕左侧强光区域 [0, 0, 100, 1000] 进行复核，以确认是否存在局部内容编辑。
- turn 3 tool=`probe` context=investigation outcome=measured：PIM 在请求区域 [0, 0, 100, 1000] 内未发现高响应（mean 0.000441, high_response_pixels=0），但发现了独立候选 c4（[699, 631, 859, 989]），其响应 0.687（区域响应中等），位置在右下。该候选与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠，且 TruFor 的候选 c1（[973, 396, 1000, 472]）也未覆盖该区域。因此，PIM 未支持原局部疑点，但发现了独立异常，需评估其是否覆盖 TruFor 未覆盖区域或提供更合理候选范围。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[0, 0, 100, 1000]（电视屏幕左侧强光区域）；[0, 0, 1000, 1000]（整体图像用于全局检查）`；Hypothesis=TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），且主要候选 c1 的响应为 0.533（接近候选提取阈值），同区可靠性为 0.995（高），但该候选区域 [973, 396, 1000, 472] 与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 不匹配。因此，需要调用 PIM 对电视屏幕左侧强光区域 [0, 0, 100, 1000] 进行复核，以确认是否存在局部内容编辑。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9842（高分，位于 [0.8,1.0] 区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。 局部内容编辑：TruFor 返回的局部篡改分数为 0.1806（图级异常信号很弱），主要候选 c1（[973, 396, 1000, 472]）响应 0.533（接近候选提取阈值），同区可靠性 0.995（高），但该候选区域与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠。PIM 在请求区域 [0, 0, 100, 1000] 内未发现高响应（mean 0.000441, high_response_pixels=0），但发现了独立候选 c4（[699, 631, 859, 989]），其响应 0.687（区域响应中等），位置在右下。该候选与原图中电视屏幕左侧强光区域 [0, 0, 100, 1000] 无交叠，且 TruFor 的候选 c1（[973, 396, 1000, 472]）也未覆盖该区域。因此，PIM 未支持原局部疑点，但发现了独立异常，需评估其是否覆盖 TruFor 未覆盖区域或提供更合理候选范围。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体 AI 生成嫌疑高（PROBE 0.9842），但局部编辑证据不足（TruFor 与 PIM 候选均未覆盖原疑点区域），故整体判定为 Fake，局部编辑状态为 Uncertain。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-385d95bb79",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.180584,
  "strength": 0.1806,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.5990427136421204,
   "anomaly_peak_normalized_1000": [
    980,
    415
   ],
   "high_response_fraction": 0.0028240435356200527,
   "confidence_mean": 0.8958203459974369,
   "low_confidence_fraction": 0.0
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     973,
     396,
     1000,
     472
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.533418,
    "reliability": 0.994612,
    "area_fraction": 0.00135,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     320,
     992,
     504,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.551768,
    "reliability": 0.78747,
    "area_fraction": 0.001093,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-2d64a928a1",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0514,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.8980392217636108,
   "anomaly_peak_normalized_1000": [
    851,
    833
   ],
   "high_response_fraction": 0.05137904023746702
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     699,
     631,
     859,
     989
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.686821,
    "reliability": null,
    "area_fraction": 0.037671,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c5",
    "bbox": [
     430,
     380,
     531,
     509
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.637508,
    "reliability": null,
    "area_fraction": 0.009657,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-ba1b8a025b",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.9842,
  "strength": 0.9842,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 }
]
```

### `mnw__Real__DIV2K_valid_HR__0824__q95`
- 重点原因：局部证据弱/无强候选时是否保持 Not tampered，planning 动作一致性
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.0158 很低；c1 [413,198,459,325] 0.8315/0.5189、c2 [433,396,459,441] 0.8456/0.4039 为高响应低可靠的小区域候选，原图自然；PIM 复核 c1 可测试假阳性（合理价值），但按策略2低图级分+无具体原图疑点已允许结束 Not tampered，属可选复核 B。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/9；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t4 返回调查(coverage_review)；R2@t8 纯重写(candidate_exclusion)`。
- **C**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/6；首次 finish 前 `trufor→pim`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=1；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "candidate_id": "c4", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [427, 143, 993, 664], "pim_bbox_normalized_1000": [427, 143, 993, 664], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.596179, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Uncertain", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": null, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_uncertain", "discussion_segments": `
- **D 首轮 planning 字段**：Suspected Region=`[330, 280, 670, 780]（船舵中心区域）`（bbox）；Suspected Anomalies=`船舵中心金属部分与木质部分的过渡略显不自然，阴影与光照方向一致，符合真实拍摄。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像中心为一个木质船舵，表面有锈迹和磨损，背景为天空、远处的棕榈树和建筑物，前景为金属栏杆和木质甲板。光线从上方投射，形成清晰的阴影。整体画面构图对称，色彩饱和度较高，具有明显的后期调色痕迹。船舵与背景的融合自然，边缘无明显异常，但船舵中心的金属部分与木质部分的过渡略显不自然，且阴影与光照方向一致，符合真实拍摄。 Suspected Anomalies: 船舵中心金属部分与木质部分的过渡略显不自然，阴影与光照方向一致，符合真实拍摄。 Suspected Region: [330, 280, 670, 780]（船舵中心区域） Tool Target & Hypothesis: <call_trufor>[330, 280, 670, 780]</call_trufor> → 评估船舵中心区域是否存在局部内容编辑，如添加、删除、替换或重绘。 </planning> <call_trufor>[330, 280, 670, 780]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> Cross-reference the expert findings with your visual observations. The original image shows a ship's wheel with a metal center and wooden spokes, with natural lighting and shadows. The TruFor tool detected a high-response region at [413, 198, 459, 325] with a mean response of 0.832 (strong regional response) and reliability of 0.519 (medium reliability). PIM, when called on the same region, found no high response (mean 0.01914, peak 0.152941, 0 high-response pixels), indicating no same-region support. However, PIM detected a high-response region at [427, 143, 993, 664] with a mean response of 0.596 (near threshold) and peak 0.733, which is a different region and not the same as the TruFor candidate. This suggests that the local editing may be more extensive than initially suspected, covering a larger area. The visual observation of the ship's wheel and its surroundings does not show any obvious signs of local editing, but the expert measurements indicate potential local tampering. How far each target is resolved: - Overall truth: No measurement has been taken yet, so the evidence for overall truth is insufficient. - Local content editing: TruFor detected a high-response region with medium reliability, and PIM detected a different high-response region with a near-threshold response. This suggests that there may be local content editing, but the evidence is not conclusive. Any concrete unresolved issue that could affect judgment or localization: - The exact nature and extent of the local editing are not clear. The TruFor candidate is a small region, while the PIM candidate is much larger. This discrepancy needs to be resolved to determine the extent of the local editing. Which remaining expert can provide valuable new evidence for that specific issue: - No remaining expert can provide new evidence for the issue of the extent of local editing, as the PIM candidate is already a different region from the TruFor candidate. The issue of the extent of local editing is not a question that can be answered by a single expert. If no such issue exists, end the investigation: - The issue of the extent of local editing is not a question that can be answered by a si…
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：<call_pim>[413, 198, 459, 325]</call_pim> → 针对 TruFor 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。
- turn 3 tool=`pim` context=investigation outcome=duplicate_skipped：<call_pim>[427, 143, 993, 664]</call_pim> → 针对 PIM 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[413, 198, 459, 325]`；Hypothesis=<call_pim>[413, 198, 459, 325]</call_pim> → 针对 TruFor 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> The overall verdict is Uncertain because the expert measurements are inconsistent: TruFor detected a high-response region with medium reliability, while PIM detected a different high-response region with a near-threshold response. This discrepancy prevents a definitive conclusion on local tampering. The visual observation does not show any obvious signs of local editing, but the expert measurements indicate potential local tampering. The issue of the extent of local editing is not a question that can be answered by a single expert, so the investigation can end now. The certainty must be null when the overall verdict is Uncertain. </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["trufor", "pim"], "report": "图像中存在局部编辑的迹象，但专家测量结果不一致，TruFor检测到高响应区域，PIM在不同区域检测到高响应，无法确定编辑的具体范围和性质。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-3b8c813be5",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.015751,
  "strength": 0.0158,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9981858134269714,
   "anomaly_peak_normalized_1000": [
    438,
    419
   ],
   "high_response_fraction": 0.0051094626641216955,
   "confidence_mean": 0.9922789612867602,
   "low_confidence_fraction": 0.003579949678986639
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     413,
     198,
     459,
     325
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.831511,
    "reliability": 0.518935,
    "area_fraction": 0.003255,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     433,
     396,
     459,
     441
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.845628,
    "reliability": 0.4039,
    "area_fraction": 0.000744,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-e93809af61",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0789,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.7333333492279053,
   "anomaly_peak_normalized_1000": [
    856,
    457
   ],
   "high_response_fraction": 0.07893711319335994
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     427,
     143,
     993,
     664
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.596179,
    "reliability": null,
    "area_fraction": 0.078667,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c1",
    "bbox": [
     413,
     198,
     459,
     325
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.831511,
    "reliability": 0.518935,
    "area_fraction": 0.003255,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- 重点原因：3aac：低 PROBE + 中等局部候选是否避免误报，finish 文字未完成审计
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.4864 近阈值；c1 [0,0,470,398] 响应 0.8202/可靠性 0.4627（高响应低可靠、大区），原图另有具体接触阴影/反射疑点。PIM 请求 c1 可复核该高响应低可靠候选（并给独立候选），策略3/4 下属于有明确价值的复核，A。）；首调分诊=`clear_local_suspicion`。
- **A**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×2; coverage_review×1; local_closing×2`。
- **B**：最终 `Fake/Tampered`（总✓=False，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Real/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing+coverage_review)`。
- **C**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)`。
- **D**：最终 `Uncertain/Uncertain`（总✓=False，局✓=False，both✓=False）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/6；首次 finish 前 `trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t4 纯重写(local_closing)`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`[300, 400, 600, 700]（无人机主体及接触地面区域）`（bbox）；Suspected Anomalies=`无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感；背景云层与天空的渐变过渡过于平滑，缺乏真实拍摄中常见的噪点或细微纹理。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一架无人机放置在悬崖边的泥土小径上，背景是壮丽的峡谷和日落天空。前景有粗壮的树干和植被，无人机的螺旋桨和机身细节清晰。整体画面色彩饱和，光影过渡自然，但无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感，背景云层与天空的渐变过渡过于平滑，缺乏真实拍摄中常见的噪点或细微纹理。 Suspected Anomalies: 无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感；背景云层与天空的渐变过渡过于平滑，缺乏真实拍摄中常见的噪点或细微纹理。 Suspected Region: [300, 400, 600, 700]（无人机主体及接触地面区域） Tool Target & Hypothesis: <call_trufor>[300, 400, 600, 700]</call_trufor> —— 该区域疑似存在局部编辑（如重绘或替换），需通过 TruFor 的局部异常检测和可靠性分析判断是否存在内容编辑。 </planning> <call_trufor>[300, 400, 600, 700]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> TruFor 在无人机主体及接触地面区域（c1，[0, 0, 470, 398]）检测到高响应（0.820），但同区可靠性为中等（0.463）。PIM 在该区域未提供佐证（pim_region_check 显示高响应像素为 0），仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），但该区域与 TruFor c1 无重叠。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 的高响应区域重合。现有证据中，TruFor 的高响应区域虽可靠性中等，但无具体同区反证（如水印、文字、自然边缘等），且 PIM 未在该区域提供佐证，仅在其他区域有独立响应，不影响 TruFor c1 的独立性。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。整体而言，局部编辑证据已足够，无需继续调用 PROBE 或其他专家。 </reasoning> <finish_investigation> Overall Truth: 无有效测量，无法判断整体真伪。 Local Content Editing: 有有效测量，TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），PIM 未在该区域提供佐证，但无具体同区反证，可支持局部 Tampered。具体疑点：无人机与地面接触处的阴影和反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。结束理由：局部编辑证据已足够，无需继续调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：<call_pim>[0, 0, 470, 398]</call_pim> —— 该区域 TruFor 响应高但可靠性中等，需通过 PIM 的高响应图确认是否为局部编辑，PIM 仅返回异常图，无图像级分数和可靠性图，可提供更清晰的局部异常定位。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[0, 0, 470, 398]（TruFor c1 候选区域，覆盖无人机主体及接触地面部分）`；Hypothesis=<call_pim>[0, 0, 470, 398]</call_pim> —— 该区域 TruFor 响应高但可靠性中等，需通过 PIM 的高响应图确认是否为局部编辑，PIM 仅返回异常图，无图像级分数和可靠性图，可提供更清晰的局部异常定位。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 4 mode=final types=['local_closing'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排…

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 局部编辑证据：TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），虽未达强档（响应≥0.75 且可靠性≥0.60），但无具体同区反证（如水印、文字、自然边缘等）。PIM 未在该区域提供佐证，仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），不影响 TruFor c1 的独立性。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。除该非强候选外，无其他有效证据（如原图具体结构、同区或其他专家响应）足以支持局部编辑。根据规则，强候选只是证据强度标记，不直接决定标签；若保留 Tampered，需逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据足以支持局部编辑。当前无足够证据支持局部 Tampered，应改为 Uncertain。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": [], "report": "无人机主体及接触地面区域存在局部编辑嫌疑，TruFor 检测到高响应（0.820），同区可靠性中等（0.463），PIM 未在该区域提供佐证，但无具体同区反证，可支持局部 Tampered。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。除该非强候选外，无其他有效证据（如原图具体结构、同区或其他专家响应）足以支持局部编辑。根据规则，强候选只是证据强度标记，不直接决定标签；若保留 Tampered，需逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据足以支持局部编辑。当前无足够证据支持局部 Tampered，应改为 Uncertain。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-2de0c29a49",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.486399,
  "strength": 0.4864,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9487990140914917,
   "anomaly_peak_normalized_1000": [
    266,
    12
   ],
   "high_response_fraction": 0.105215,
   "confidence_mean": 0.8696039133703709,
   "low_confidence_fraction": 0.06237
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     0,
     0,
     470,
     398
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.820216,
    "reliability": 0.462698,
    "area_fraction": 0.078285,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     0,
     782,
     215,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.642408,
    "reliability": 0.561373,
    "area_fraction": 0.023185,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-7a7663bcdf",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0038,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.6431372761726379,
   "anomaly_peak_normalized_1000": [
    496,
    477
   ],
   "high_response_fraction": 0.003805
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     0,
     0,
     470,
     398
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.820216,
    "reliability": 0.462698,
    "area_fraction": 0.078285,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     0,
     782,
     215,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.642408,
    "reliability": 0.561373,
    "area_fraction": 0.023185,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `columbia__canonxt_kodakdcs330_sub_19__edited`
- 重点原因：单局部专家强证据 + 低 PROBE 是否采纳为 Fake/Tampered
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`D`（TruFor 图级 0.99999、c1 [454,708,766,1000] 响应 0.988/可靠性 0.981 为强候选高可靠，定位充分（策略1可直接支持 Tampered，本无需 PIM）。模型 PIM 理由为“需调用 PIM 以确认局部编辑是否为 AI 生成或后期添加”，试图解决 PROBE 低（0.0123）与局部 Tampered 的矛盾；PIM 只有局部异常热图，无图级分数/来源判别能力，不能回答是否为 AI 生成或后期添加，调用理由与工具能力不匹配。）；首调分诊=`clear_local_suspicion`。
- **A**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor`；首调 `trufor`；专家调用/模型轮次 1/2；首次 finish 前 `—`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **B**：最终 `Uncertain/Tampered`（总✓=False，局✓=True，both✓=False）；调用顺序 `trufor→probe→pim`；首调 `trufor`；专家调用/模型轮次 3/9；首次 finish 前 `trufor`；首次正式裁决 `Uncertain/Tampered`；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)；R2@t7 纯重写(coverage_review)`。
- **C**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor`；首调 `trufor`；专家调用/模型轮次 1/3；首次 finish 前 `trufor`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/5；首次 finish 前 `trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 1，未采纳 0，否决类=`{}`）；双专家同区候选=1（采纳 1）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`[710, 460, 999, 760]`（bbox）；Suspected Anomalies=`右下角区域存在疑似添加或替换的叶片，边缘与背景融合不自然，纹理与主体植物叶片略有差异。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一盆置于窗台的绿植，植物叶片宽大，叶脉清晰，盆器为编织篮状，放置于黑色托盘上。窗台为浅色木质纹理，左侧有窗户透入自然光。图像右下角区域存在一个明显与主体植物不连贯的绿色叶片区域，其边缘与背景融合不自然，纹理与主体植物叶片略有差异，疑似后期添加或替换。 Suspected Anomalies: 右下角区域存在疑似添加或替换的叶片，边缘与背景融合不自然，纹理与主体植物叶片略有差异。 Suspected Region: [710, 460, 999, 760] Tool Target & Hypothesis: 调用 TruFor 进行局部内容编辑检测，重点检查右下角疑似添加的叶片区域，判断是否存在局部编辑痕迹。 </planning> <call_trufor>[710, 460, 999, 760]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> TruFor 和 PIM 均在右下角区域（[454, 708, 766, 1000]）检测到高响应异常，且响应强度均达到强候选标准（TruFor 响应 0.988，可靠性 0.981；PIM 响应 0.964）。两者热区高度重叠（IoU 0.973），且原图中该区域存在与主体植物叶片纹理和边缘不一致的绿色叶片，视觉上存在局部编辑嫌疑。现有证据未发现任何具体同区反证（如水印、文字、自然边缘等），且该区域无可见编辑痕迹，但强专家证据足以支持局部 Tampered。整体真相尚未测量，但局部编辑证据已充分，无需再调用 PROBE。 </reasoning> <finish_investigation> Overall truth: 无有效测量，无法判断整体真伪。 Local content editing: 证据充分，TruFor 和 PIM 均在右下角区域 [454, 708, 766, 1000] 检测到强候选异常，且无具体同区反证，支持局部 Tampered。 Concrete unresolved doubt: 无。 Why ending: 局部编辑证据已充分，且无具体同区反证，无需继续调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：调用 PIM 对该区域进行复核，确认是否存在局部编辑痕迹，并评估其与 TruFor 的一致性。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[710, 460, 999, 760]`；Hypothesis=调用 PIM 对该区域进行复核，确认是否存在局部编辑痕迹，并评估其与 TruFor 的一致性。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> TruFor 和 PIM 均在右下角区域 [454, 708, 766, 1000] 检测到强候选异常，响应强度高（TruFor 0.988，PIM 0.964），同区可靠性高（TruFor 0.981），且无具体同区反证（如水印、文字、自然边缘等）。该区域视觉上存在与主体植物叶片纹理和边缘不一致的绿色叶片，虽无明显编辑痕迹，但强专家证据足以支持局部 Tampered。整体真相未测量，但局部编辑证据已充分，无需再调用 PROBE。根据规则，当 local_manipulation=Tampered 时，overall verdict 必须为 Fake。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [454, 708, 766, 1000], "reason": "TruFor 和 PIM 均在该区域检测到强候选异常，响应强度高且无具体同区反证，支持局部编辑", "evidence": ["E-25eead93e2", "E-7b08a7147b"]}], "certainty": "High", "primary_evidence": ["trufor", "pim"], "report": "图像右下角区域存在局部编辑痕迹，TruFor 和 PIM 均检测到强候选异常，且无具体同区反证，支持局部 Tampered，整体为 Fake。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-25eead93e2",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.999989,
  "strength": 1.0,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9999802112579346,
   "anomaly_peak_normalized_1000": [
    665,
    722
   ],
   "high_response_fraction": 0.0694919162326389,
   "confidence_mean": 0.9909504614069091,
   "low_confidence_fraction": 0.0
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     454,
     708,
     766,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.987994,
    "reliability": 0.980737,
    "area_fraction": 0.069492,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-7b08a7147b",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0695,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960784316062927,
   "anomaly_peak_normalized_1000": [
    548,
    911
   ],
   "high_response_fraction": 0.06953373661747685
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     454,
     708,
     766,
     1000
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.987994,
    "reliability": 0.980586,
    "area_fraction": 0.070449,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__55762__edited`
- 重点原因：首调 TruFor 含整图 bbox + PIM 更准确定位与采纳
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.8578；c1 [406,365,652,529] 响应 0.854/可靠性 0.5459（高响应、可靠性中低<.60），原图乐高/苔藓边界过渡不自然的具体疑点未决。按策略3 PIM 请求 c1 可做同区复核，属于有价值且必要的复核（否则高响应低可靠候选难以定论）。）；首调分诊=`borderline_local_doubt`。
- **A**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1`。
- **B**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)`。
- **C**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/8；首次 finish 前 `trufor→pim`；首次正式裁决 `Uncertain/Tampered`；LAST CHECK：`R1@t4 纯重写(local_closing+coverage_review)`。
- **D**：最终 `Fake/Tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/6；首次 finish 前 `trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t4 纯重写(local_closing)`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=1（采纳 1）；PIM 新/重定位候选=3；PIM 未确认降级疑点=0；误引用疑点=1；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "autosplice__55762__edited", "candidate_id": "c1", "introduced_by": "trufor", "expert_sources": ["pim", "trufor"], "pim_only": false, "bbox_final_normalized_1000": [406, 365, 652, 529], "pim_bbox_normalized_1000": [445, 421, 582, 529], "trufor_bbox_normalized_1000": [406, 365, 652, 529], "pim_trufor_bbox_iou": 0.3667, "pim_to_trufor_area_ratio": 0.367, "pim_response": 0.589266, "trufor_response": 0.853942, "trufor_reliability": 0.545521, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": true, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": 0.0155, "trufor_bbox_gt_mask_iou": 0.0423, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_tampered_ci`
  - `{"sample_id": "autosplice__55762__edited", "candidate_id": "c2", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [562, 518, 570, 526], "pim_bbox_normalized_1000": [562, 518, 570, 526], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.511765, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0001, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_tampered_cited", "discussion_segments": []}`
  - `{"sample_id": "autosplice__55762__edited", "candidate_id": "c3", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [457, 524, 461, 526], "pim_bbox_normalized_1000": [457, 524, 461, 526], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.509804, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": true, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": true, "referenced_in_final_text": false, "pim_bbox_gt_mask_iou": 0.0, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_tampered_cited", "discussion_segments": []}`
- **D 误引用疑点句子**：
  - pim_peak_cited_as_region_response: PIM 在 [445, 421, 582, 529] 区域检测到响应 0.722（高响应），虽未达强档（PIM 强档要求响应≥0.90），但响应已显著高于阈值，且与 TruFor 重叠。
- **D 首轮 planning 字段**：Suspected Region=`[200, 300, 600, 500]（覆盖黑色块状物与地面接触区域及部分积木边缘）`（bbox）；Suspected Anomalies=`黑色块状物与地面接触处阴影过渡不自然，乐高积木边缘与背景融合略显不真实，部分积木块的透视关系与阴影方向不完全一致。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像前景为模糊的绿色苔藓状地面，中景有由乐高积木拼搭的微型场景，包括绿色树状结构、黑色块状物、黄色和白色积木块，背景为纯白色。整体景深较浅，前景虚化，中景主体相对清晰，但边缘略显不自然。乐高积木的纹理和边缘在某些区域与背景融合，部分积木块的阴影和接触关系不完全符合物理规律，例如黑色块状物与地面接触处缺乏自然阴影过渡。图像整体风格类似微缩摄影，但局部细节（如积木边缘、阴影）存在轻微不协调感。 Suspected Anomalies: 黑色块状物与地面接触处阴影过渡不自然，乐高积木边缘与背景融合略显不真实，部分积木块的透视关系与阴影方向不完全一致。 Suspected Region: [200, 300, 600, 500]（覆盖黑色块状物与地面接触区域及部分积木边缘） Tool Target & Hypothesis: <call_trufor>[200, 300, 600, 500] → 该区域疑似局部编辑（阴影过渡异常、边缘融合不自然），TruFor 可提供局部异常图和可靠性分析，判断是否存在添加、替换或重绘。 </planning> <call_trufor>[200, 300, 600, 500]</call_trufor>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<planning> Visual Observation: 在 TruFor 和 PIM 共同覆盖的区域 [445, 421, 582, 529] 内，原图显示黑色块状物与地面接触处阴影过渡异常：阴影边缘模糊、方向不一致，且与地面接触处缺乏自然的接触阴影。该区域的积木边缘与背景融合略显不自然，部分积木块的透视关系与阴影方向不完全一致，符合局部编辑的视觉疑点。 Suspected Anomalies: 黑色块状物与地面接触处阴影过渡不自然，积木边缘与背景融合不真实，透视关系与阴影方向不一致。 Suspected Region: [445, 421, 582, 529]（TruFor 与 PIM 重叠响应区域） Tool Target & Hypothesis: <finish_investigation> → 两个目标均已获得有效测量：整体真假未测（probe 未调用），局部编辑已通过 TruFor 和 PIM 独立确认。TruFor 在 [406, 365, 652, 529] 区域检测到高响应（0.854），同区可靠性中等（0.546）；PIM 在 [445, 421, 582, 529] 区域检测到高响应（0.722），与 TruFor 重叠（IoU 0.376），支持局部编辑。无具体同区反证（无可见水印/文字/自然边缘解释热区），且编辑痕迹肉眼难辨。局部编辑证据充分，可支持局部 Tampered 与总体 Fake，无需继续调查。 </planning> <finish_investigation> Overall truth: 无有效测量（probe 未调用），无法判断整体真假。 Local content editing: 有效测量存在（TruFor 和 PIM），在 [445, 421, 582, 529] 区域检测到高响应，与 TruFor 重叠（IoU 0.376），支持局部编辑。无具体同区反证，编辑痕迹肉眼难辨。局部编辑证据充分，可支持局部 Tampered 与总体 Fake。 Concrete unresolved doubt: 无。局部编辑证据已通过两个独立专家确认，且无具体同区反证，可支持局部 Tampered 与总体 Fake。 Why ending: 局部编辑证据已充分，且无具体同区反证，可支持局部 Tampered 与总体 Fake。整体真假未测，但局部编辑已确认，无需继续调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`pim` context=investigation outcome=measured：<call_pim>[406, 365, 652, 529] → 该区域疑似局部编辑（阴影过渡异常、边缘融合不自然），PIM 可提供局部异常图，判断是否存在添加、替换或重绘。PIM 为 map-only 工具，仅返回异常图，无图像级分数和可靠性图，可补充 TruFor 的定位和异常强度。

**D 组 PIM 调用理由（逐次）**
- turn 2 timing=proactive_before_first_formal context=investigation；Suspected Region=`[406, 365, 652, 529]（TruFor 高响应候选区域）`；Hypothesis=<call_pim>[406, 365, 652, 529] → 该区域疑似局部编辑（阴影过渡异常、边缘融合不自然），PIM 可提供局部异常图，判断是否存在添加、替换或重绘。PIM 为 map-only 工具，仅返回异常图，无图像级分数和可靠性图，可补充 TruFor 的定位和异常强度。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 4 mode=final types=['local_closing'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排…

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 局部编辑证据：TruFor 在 [406, 365, 652, 529] 区域检测到响应 0.854（区域响应明显），同区可靠性 0.546（中等），虽未达强档（强档要求响应≥0.75 且可靠性≥0.60），但响应已明显高于阈值，且与 PIM 重叠（IoU 0.376）。PIM 在 [445, 421, 582, 529] 区域检测到响应 0.722（高响应），虽未达强档（PIM 强档要求响应≥0.90），但响应已显著高于阈值，且与 TruFor 重叠。两者均支持局部编辑，且无具体同区反证（无可见水印/文字/自然边缘解释热区），编辑痕迹肉眼难辨。原图中黑色块状物与地面接触处阴影过渡异常、积木边缘与背景融合不自然、透视关系与阴影方向不一致，符合局部编辑的视觉疑点。因此，尽管非强候选，但已有足够有效证据支持局部 Tampered。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [445, 421, 582, 529], "reason": "TruFor 和 PIM 在该区域检测到高响应，与 TruFor 重叠（IoU 0.376），支持局部编辑；无具体同区反证，编辑痕迹肉眼难辨。", "evidence": ["E-7128aa3b2f", "E-5cecfa3111"]}], "certainty": "High", "primary_evidence": ["trufor", "pim"], "report": "图像局部存在编辑痕迹，TruFor 和 PIM 在 [445, 421, 582, 529] 区域检测到高响应，与 TruFor 重叠（IoU 0.376），支持局部编辑；无具体同区反证，编辑痕迹肉眼难辨。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-7128aa3b2f",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.857823,
  "strength": 0.8578,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9907007217407227,
   "anomaly_peak_normalized_1000": [
    522,
    428
   ],
   "high_response_fraction": 0.02365579044117647,
   "confidence_mean": 0.9458326385623557,
   "low_confidence_fraction": 0.012189797794117647
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     406,
     365,
     652,
     529
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.853942,
    "reliability": 0.545521,
    "area_fraction": 0.023656,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-5cecfa3111",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.009,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.7215686440467834,
   "anomaly_peak_normalized_1000": [
    553,
    460
   ],
   "high_response_fraction": 0.008995863970588235
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     406,
     365,
     652,
     529
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.853942,
    "reliability": 0.545881,
    "area_fraction": 0.023679,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     562,
     518,
     570,
     526
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.511765,
    "reliability": null,
    "area_fraction": 6.9e-05,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_110_gecko__edited`
- 重点原因：TruFor 中等候选 + PIM 响应区域外峰值/定位关系
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.5091 临界；c1 [271,563,656,1000] 0.7351/0.3958（响应接近高但<.75、可靠性低）、c2 0.6295/0.4453、c3 0.7383/0.5584；原图三只蜥蜴纹理均匀仍有疑点。PIM 请求 c1 复核低可靠近高响应候选有合理价值，但现有证据也可保留 Uncertain/结束，属 B（可选复核）。）；首调分诊=`borderline_local_doubt`。
- **A**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×1; coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Fake/Not tampered`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 三只绿色蜥蜴被放置在一只人类手掌上，背景为岩石。蜥蜴皮肤纹理细腻，有鳞片细节，眼睛反光自然。手部皮肤纹理、褶皱和指甲细节清晰，与蜥蜴接触处有自然的阴影和接触阴影。蜥蜴与手的接触边缘过渡自然，无明显合成痕迹。整体光照一致，阴影方向一致，透视关系合理。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> 整体真相：PROBE 返回原始分数 0.6929，落在 [0.6, 0.8) 区间，方向为增强整图 AI 生成嫌疑，支持整体为 Fake。该分数未达到最高档，且未提供局部编辑证据，但不能排除真实拍摄后编辑的可能性。 局部内容编辑：TruFor 返回图级异常分数 0.5091（接近阈值），并提供三个自有候选（c1、c2、c3），其中 c1 响应 0.735（区域响应中等），同区可靠性 0.396（偏低），bbox [271, 563, 656, 1000]。PIM 未在该区域提供佐证，但未否定 TruFor 的可靠独立证据。现有证据未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），但未提供具体同区反证，且图像无明显编辑痕迹。 当前调查状态：整体真相已获得有效测量（PROBE），局部内容编辑已获得有效测量（TruFor/PIM），且无具体局部异常可进一步调查。PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证。根据规则，即使整体为 Fake，仍需调查局部编辑，但当前证据未达到强候选标准，且无具体同区反证，可结束调查。 结束调查：整体真相已获得有效测量（PROBE），局部内容编辑已获得有效测量（TruFor/PIM），且无具体局部异常可进一步调查。PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证。根据规则，即使整体为 Fake，仍需调查局部编辑，但当前证据未达到强候选标准，且无具体同区反证，可结束调查。 </reasoning> <finish_investigation> 整体真相：PROBE 返回原始分数 0.6929，落在 [0.6, 0.8) 区间，方向为增强整图 AI 生成嫌疑，支持整体为 Fake。该分数未达到最高档，且未提供局部编辑证据，但不能排除真实拍摄后编辑的可能性。 局部内容编辑：TruFor 返回图级异常分数 0.5091（接近阈值），并提供三个自有候选（c1、c2、c3），其中 c1 响应 0.735（区域响应中等），同区可靠性 0.396（偏低），bbox [271, 563, 656, 1000]。PIM 未在该区域提供佐证，但未否定 TruFor 的可靠独立证据。现有证据未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），但未提供具体同区反证，且图像无明显编辑痕迹。 当前调查状态：整体真相已获得有效测量（PROBE），局部内容编辑已获得有效测量（TruFor/PIM），且无具体局部异常可进一步调查。PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证。根据规则，即使整体为 Fake，仍需调查局部编辑，但当前证据未达到强候选标准，且无具体同区反证，可结束调查。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`trufor` context=investigation outcome=measured：<reasoning> PROBE 返回的原始分数为 0.6929，落在 [0.6, 0.8) 区间，属于“较高”档，方向为增强整图 AI 生成嫌疑。该分数支持整体为 Fake，但未达到最高档（[0.8,1]），且未提供局部编辑证据。图像整体视觉上自然，无明显合成痕迹，但 PROBE 作为全局分类器，其高分仅表明存在 AI 生成嫌疑，不能排除局部编辑或真实拍摄后编辑的可能性。当前无局部编辑测量，且无视觉异常可指向具体编辑区域。 整体真相：PROBE 提供了支持整体为 Fake 的证据（高分），但未提供局部编辑证据，且未排除真实拍摄后编辑的可能性。 局部内容编辑：无任何局部编辑测量，无法判断是否存在局部添加、删除或替换。 当前调查状态：整体真相已获得有效测量（PROBE），局部内容编辑尚未测量（trufor/pim 未调用）。由于 PROBE 高分支持整体为 Fake，但局部编辑尚未调查，且图像无明显局部异常，需进一步调查局部编辑是否存在。根据规则，即使整体为 Fake，仍需调查局部编辑。…
- turn 3 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**D 组 PIM 调用理由（逐次）**
- turn 3 timing=proactive_before_first_formal context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 整体真相：PROBE 返回原始分数 0.6929，落在 [0.6, 0.8) 区间，方向为增强整图 AI 生成嫌疑，支持整体为 Fake。该分数未达到最高档，且未提供局部编辑证据，但不能排除真实拍摄后编辑的可能性。 局部内容编辑：TruFor 返回图级异常分数 0.5091（接近阈值），并提供三个自有候选（c1、c2、c3），其中 c1 响应 0.735（区域响应中等），同区可靠性 0.396（偏低），bbox [271, 563, 656, 1000]。PIM 未在该区域提供佐证，但未否定 TruFor 的可靠独立证据。现有证据未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），但未提供具体同区反证，且图像无明显编辑痕迹。 当前调查状态：整体真相已获得有效测量（PROBE），局部内容编辑已获得有效测量（TruFor/PIM），且无具体局部异常可进一步调查。PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证。根据规则，即使整体为 Fake，仍需调查局部编辑，但当前证据未达到强候选标准，且无具体同区反证，可结束调查。 正式裁决：整体真相已获得有效测量（PROBE），局部内容编辑已获得有效测量（TruFor/PIM），且无具体局部异常可进一步调查。PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证。根据规则，即使整体为 Fake，仍需调查局部编辑，但当前证据未达到强候选标准，且无具体同区反证，可结束调查。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["probe"], "report": "PROBE 高分支持整体为 Fake，但局部编辑证据未达到强候选标准，且无具体同区反证，局部编辑状态为 Uncertain。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-7e360715e6",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.692905,
  "strength": 0.6929,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-fb736e30ee",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.509136,
  "strength": 0.5091,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9843387007713318,
   "anomaly_peak_normalized_1000": [
    68,
    83
   ],
   "high_response_fraction": 0.17480754852294922,
   "confidence_mean": 0.7189577918883856,
   "low_confidence_fraction": 0.1480388641357422
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     271,
     563,
     656,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.735061,
    "reliability": 0.395845,
    "area_fraction": 0.068192,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     273,
     0,
     590,
     309
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.629508,
    "reliability": 0.445318,
    "area_fraction": 0.061218,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-c46e012746",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0263,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9098039269447327,
   "anomaly_peak_normalized_1000": [
    331,
    461
   ],
   "high_response_fraction": 0.026287078857421875
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     271,
     563,
     656,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.735061,
    "reliability": 0.395845,
    "area_fraction": 0.068192,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     273,
     0,
     590,
     309
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.629508,
    "reliability": 0.445318,
    "area_fraction": 0.061218,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `mnw__Real__DIV2K_valid_HR__0858__q95`
- 重点原因：低异常真图：无强候选/弱候选是否保持 Not tampered
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.0950 很低；c1–c3 响应仅 0.652–0.675、可靠性 0.488–0.519（均未达 .75/.60 强档），无强候选；原图无具体未决疑点。模型理由“其可靠性不足…需调用 PIM 二次检测，以验证 TruFor 的异常响应是否真实或可解释”属追求更确定/工具复核，按策略2/5已有证据已可结束。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×1; coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/10；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion)；R3@t8 返回调查(candidate_exclusion)`。
- **D**：最终 `Real/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe→trufor`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t4 返回调查(candidate_exclusion)；R2@t7 纯重写(candidate_exclusion)`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=1；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `pim_candidate_events`**：
  - `{"sample_id": "mnw__Real__DIV2K_valid_HR__0858__q95", "candidate_id": "c4", "introduced_by": "pim", "expert_sources": ["pim"], "pim_only": true, "bbox_final_normalized_1000": [659, 261, 723, 482], "pim_bbox_normalized_1000": [659, 261, 723, 482], "trufor_bbox_normalized_1000": null, "pim_trufor_bbox_iou": null, "pim_to_trufor_area_ratio": null, "pim_response": 0.644977, "trufor_response": null, "trufor_reliability": null, "is_strong_candidate": false, "final_overall_verdict": "Real", "final_local_manipulation": "Not tampered", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": null, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "non_strong_not_tampered", "discussion_segments": `
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示了一个大型橙色菌类生长在森林地表，周围散落枯枝落叶，右侧有绿色苔藓覆盖的树干。菌体表面纹理丰富，边缘有自然褶皱，内部呈灰白色，与周围环境光影一致，阴影过渡自然，无明显合成痕迹。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: 首调 PROBE，评估整图是否为AI生成，因无明显局部异常，优先判断整体真伪。 </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<planning> Visual Observation: 图像中菌体表面纹理自然，边缘与背景落叶、苔藓树干融合良好，阴影过渡自然，无明显合成或重绘痕迹。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: TruFor 返回的局部异常分数 0.0950（图级异常信号很弱），且所有候选响应均未达强档（区域响应中等，同区可靠性中等），无具体同区反证。图像整体自然，无局部编辑迹象。根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查。当前无具体局部异常，且 TruFor 未发现强候选，故可结束调查。 </planning> <finish_investigation> Overall truth: PROBE 返回原始分数 0.000321（低分段），方向为 Real，显著削弱整图 AI 生成嫌疑，但不独立决定局部编辑。Local content editing: TruFor 返回局部异常分数 0.0950（图级异常信号很弱），所有候选响应均未达强档（区域响应中等，同区可靠性中等），无具体同区反证，无可见编辑痕迹。Concrete unresolved doubt: 无。Why ending: 无具体局部异常，且 TruFor 未发现强候选，图像整体自然，无编辑迹象，符合结束条件。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 2 tool=`trufor` context=investigation outcome=measured：<reasoning> PROBE 返回原始分数 0.000321，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数为模型自身未校准的预测概率，非项目目标数据校准值，且不独立决定局部编辑。整体真伪判断依据此分数，但局部编辑仍需独立调查。当前无局部编辑测量，且图像无明显局部异常，但根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查。局部编辑调查可由 TruFor 或 PIM 完成，但当前无具体局部异常可优先调用，故需继续调查。调用 TruFor 以获取局部编辑证据，因其可提供异常图与置信度图，有助于判断是否存在局部内容编辑。 </reasoning> <call_trufor></call_trufor>
- turn 5 tool=`pim` context=review_investigation outcome=measured：调用 PIM 对候选 c2 区域进行复核，以确认是否存在局部编辑。PIM 为 map-only 工具，可提供异常图，但无图像级分数和置信度图，可作为 TruFor 的补充。

**D 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=review_investigation；Suspected Region=`none`；Hypothesis=调用 PIM 对候选 c2 区域进行复核，以确认是否存在局部编辑。PIM 为 map-only 工具，可提供异常图，但无图像级分数和置信度图，可作为 TruFor 的补充。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 4 mode=normal types=['candidate_exclusion'] allowed_tools=['pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [374, 140, 763, 482]，来源 trufor，可靠性 0.487873）。局部证据采纳与融合：局部编辑可能融合、重绘或重新编码，肉眼可能看不到痕迹。视觉观察描述内容、空间关系、语义疑点与可能的非编辑解释；局部专家测量肉眼难以直接看到的异常信号。可靠且充分的专家证据应优先采纳；“画面自然/没有明显接缝/物体看起来合理/无法描述修改过程”不是具体同区反证，不能据此否决强专家证据。只有原图中实际存在且位置、形状、覆盖范围能解释热区的结构（水印、logo、时间戳、边框、文字、反射、自然边缘等）才是具体同区反证；不能靠猜测存在水印/压缩/自然纹理排除，也不能因某候选是水印忽视其他独立内容候选。TruFor 需区分图级异常分数、候选区域响应、同区可靠性和区域外峰值，不能简单相乘；`strong_candid…
- round 1 turn 7 mode=final types=['candidate_exclusion'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [374, 140, 763, 482]，来源 trufor，可靠性 0.487873）。局部证据采纳与融合：局部编辑可能融合、重绘或重新编码，肉眼可能看不到痕迹。视觉观察描述内容、空间关系、语义疑点与可能的非编辑解释；局部专家测量肉眼难以直接看到的异常信号。可靠且充分的专家证据应优先采纳；“画面自然/没有明显接缝/物体看起来合理/无法描述修改过程”不是具体同区反证，不能据此否决强专家证据。只有原图中实际存在且位置、形状、覆盖范围能解释热区的结构（水印、logo、时间戳、边框、文字、反射、自然边缘等）才是具体同区反证；不能靠猜测存在水印/压缩/自然纹理排除，也不能因某候选是水印忽视其他独立内容候选。TruFor 需区分图级异常分数、候选区域响应、同区可靠性和区域外峰值，不能简单相乘；`strong_candidate` 是强度标记而非标签：TruFor 强候选=自有区域平均响应≥0.75 且同区可靠性≥0.60，PIM 强候选=自有区域平均响应≥0.90（无可靠性图，高响应≠高可靠）。强 TruFor 响应+高同区可靠性且无具体同区反证时，即使看不见编辑痕迹或无法重建原始内容，也可独立支…

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回原始分数 0.000321（低分段），方向为 Real，显著削弱整图 AI 生成嫌疑，但不独立决定局部编辑。TruFor 返回局部异常分数 0.0950（图级异常信号很弱），所有候选响应均未达强档（区域响应中等，同区可靠性中等），无具体同区反证，无可见编辑痕迹。PIM 返回候选 c4（区域响应中等，无同区 TruFor 支持），覆盖区域为自然纹理，无可见编辑痕迹。候选 c2（bbox [374, 140, 763, 482]）位于菌体上部，覆盖区域为自然纹理，无可见编辑痕迹。图像整体自然，无局部编辑迹象。根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查。当前无具体局部异常，且 TruFor 与 PIM 均未发现强候选，故可结束调查。图像整体自然，无局部编辑迹象，符合结束条件。 </reasoning> <verdict> {"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor", "pim"], "report": "图像整体自然，无局部编辑迹象，PROBE 低分支持真实拍摄，TruFor 与 PIM 均未发现强候选支持局部篡改。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-5a2bd711af",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.000321,
  "strength": 0.0003,
  "support": "Real",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-1ee496a432",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.094972,
  "strength": 0.095,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.981327474117279,
   "anomaly_peak_normalized_1000": [
    545,
    811
   ],
   "high_response_fraction": 0.1056003817456186,
   "confidence_mean": 0.9159625219995771,
   "low_confidence_fraction": 0.05520959858869802
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     370,
     481,
     747,
     832
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.67487,
    "reliability": 0.519443,
    "area_fraction": 0.050315,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     374,
     140,
     763,
     482
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.652349,
    "reliability": 0.487873,
    "area_fraction": 0.039208,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-f370071e8f",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.011,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.800000011920929,
   "anomaly_peak_normalized_1000": [
    683,
    449
   ],
   "high_response_fraction": 0.010990731100699867
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     370,
     481,
     747,
     832
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.67487,
    "reliability": 0.519443,
    "area_fraction": 0.050315,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     374,
     140,
     763,
     482
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.652349,
    "reliability": 0.487873,
    "area_fraction": 0.039208,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_024_cat__original`
- 重点原因：C→D 标签/正确性/PIM调用变化（非重点清单）
- 真值：总体/局部 = `Fake/Not tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.3692 低；c1 全图 [27,0,1000,1000] 响应 0.8298/可靠性 0.4061（高响应低可靠、覆盖全图定位不清），c2 可见 Imagen 水印 [946,856,996,990] 0.762/0.9217 强但可由水印解释。PIM 复核 c1 宽泛候选有合理价值（确认 c1 是否真实/定位），但已有低图级分+水印解释允许结束为 Not tampered；模型 PIM 理由是复核 c1 同区可靠性中等/覆盖全图，属 B（合理但非必需）。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1; local_closing×1`。
- **B**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)；R2@t6 纯重写(candidate_exclusion)`。
- **C**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D 采纳摘要**：强 TruFor 候选=True（采纳 0，未采纳 1，否决类=`{'other_or_unclear': 1}`）；双专家同区候选=1（采纳 0）；PIM 新/重定位候选=1；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D `strong_trufor_not_adopted_candidates`**：
  - `{"candidate_id": "c2", "bbox": [946, 856, 996, 990], "trufor_response": 0.761987, "trufor_reliability": 0.921513, "pim_response": 0.686902, "outcome_class": "strong_not_adopted_other_reference", "rejection_class": "other_or_unclear", "discussion_segments": ["局部内容编辑：TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其候选 c2（bbox [946, 856, 996, 990]）响应 0.762（区域响应明显），同区可靠性 0.922（高），且 PIM 在该区域响应 0.687（区域响应中等），两者热区实际相交（mask IoU 0.528），可作为同区响应"]}`
- **D `pim_candidate_events`**：
  - `{"sample_id": "eb_gen_024_cat__original", "candidate_id": "c2", "introduced_by": "trufor", "expert_sources": ["pim", "trufor"], "pim_only": false, "bbox_final_normalized_1000": [946, 856, 996, 990], "pim_bbox_normalized_1000": [946, 872, 983, 990], "trufor_bbox_normalized_1000": [946, 856, 996, 990], "pim_trufor_bbox_iou": 0.6516, "pim_to_trufor_area_ratio": 0.652, "pim_response": 0.686902, "trufor_response": 0.761987, "trufor_reliability": 0.921513, "is_strong_candidate": true, "final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "adopted_as_tampered": false, "controller_audit_adopted_as_tampered": false, "excluded_by_visible_structure": false, "cited_in_final_suspicious_regions": false, "referenced_in_final_text": true, "pim_bbox_gt_mask_iou": null, "trufor_bbox_gt_mask_iou": null, "localization_improved_vs_trufor": false, "outcome_class": "strong_not_adopted_other`
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 画面中有四只橘猫围绕一个黑色托盘，托盘上放着多个白色奶油小蛋糕，蛋糕顶部有红色装饰物。地面铺有带粉色圆点的浅色地毯，背景为浅蓝色墙面。猫咪毛发纹理清晰，眼神、爪子、耳朵等细节自然。蛋糕装饰物颜色鲜艳，与奶油形成对比。右下角有“Imagen”水印。整体画面色彩饱和度较高，光影柔和，无明显压缩痕迹或传感器噪声。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: 首调 PROBE，因其主要怀疑整图生成/全局纹理/语义异常，且无明确局部疑点。 </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，属于“较高”档，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。当前无局部编辑测量，但 PROBE 高分已提供整体真伪方向性证据。 整体真伪：PROBE 有效测量，分数 0.7546 属于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。 局部编辑：尚未测量，无任何局部工具返回有效测量，无法判断是否存在局部内容编辑或定位。 当前无具体局部疑点（如边缘异常、纹理重复、背景融合异常等），且 PROBE 已提供足够整体真伪证据。根据规则，即使整体 Fake 已确认，仍需调查局部编辑，但当前无局部工具测量，且无具体局部疑点驱动进一步调查。PROBE 高分已支持整体 Fake，局部未测量不构成继续调查的必要条件，因无具体未解决疑点影响判断或定位。 调查可结束：整体真伪有 PROBE 有效测量支持 Fake，局部编辑无测量但无具体疑点驱动继续调查，且无其他未测量工具可补充局部证据。PROBE 高分已足够支持整体 Fake，无需依赖局部编辑测量。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。 局部内容编辑：无任何局部工具返回有效测量，无法判断是否存在局部内容编辑或定位。 无具体未解决疑点影响判断或定位，且无其他未测量工具可补充局部证据。PROBE 高分已足够支持整体 Fake，无需依赖局部编辑测量。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：调用 TruFor 进行局部编辑检查，因当前无局部编辑测量，且无具体局部疑点，但为完整调查局部目标，TruFor 可提供局部编辑可能性的初步评估。
- turn 5 tool=`pim` context=investigation outcome=measured：调用 PIM 对 TruFor 返回的 c1 候选区域 [27, 0, 1000, 1000] 进行复核，因 TruFor 在该区域响应强（0.830）但同区可靠性中等（0.406），且无具体局部疑点，PIM 可提供更精确的局部异常定位与响应强度，以评估是否支持局部编辑。

**D 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=调用 PIM 对 TruFor 返回的 c1 候选区域 [27, 0, 1000, 1000] 进行复核，因 TruFor 在该区域响应强（0.830）但同区可靠性中等（0.406），且无具体局部疑点，PIM 可提供更精确的局部异常定位与响应强度，以评估是否支持局部编辑。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 整体真伪：PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。 局部内容编辑：TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其候选 c2（bbox [946, 856, 996, 990]）响应 0.762（区域响应明显），同区可靠性 0.922（高），且 PIM 在该区域响应 0.687（区域响应中等），两者热区实际相交（mask IoU 0.528），可作为同区响应。该区域无具体可见结构（如水印、文字、自然边缘）能解释异常，且无其他独立候选或更完整定位。因此，局部编辑证据不足，无法确认是否存在局部内容编辑。 当前无具体未解决疑点影响判断或定位：PROBE 已支持整体 Fake，局部编辑虽有 TruFor/PIM 同区响应但无具体可见结构解释，且无其他独立候选或更完整定位，不足以支持局部 Tampered。因此，调查可结束。 调查可结束：整体真伪有 PROBE 有效测量支持 Fake，局部编辑虽有 TruFor/PIM 同区响应但无具体可见结构解释，且无其他独立候选或更完整定位，不足以支持局部 Tampered。因此，调查可结束。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。局部编辑虽有 TruFor/PIM 同区响应但无具体可见结构解释，且无其他独立候选或更完整定位，不足以支持局部 Tampered。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-1e699b5a1b",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.754647,
  "strength": 0.7546,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-a93c612664",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.369151,
  "strength": 0.3692,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9805610775947571,
   "anomaly_peak_normalized_1000": [
    585,
    612
   ],
   "high_response_fraction": 0.5238962173461914,
   "confidence_mean": 0.677147442003033,
   "low_confidence_fraction": 0.4482851028442383
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     27,
     0,
     1000,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.829808,
    "reliability": 0.406118,
    "area_fraction": 0.518466,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     946,
     856,
     996,
     990
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.761987,
    "reliability": 0.921513,
    "area_fraction": 0.004653,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-0f7eaa9c60",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.003,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9058823585510254,
   "anomaly_peak_normalized_1000": [
    973,
    926
   ],
   "high_response_fraction": 0.0029554367065429688
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     27,
     0,
     1000,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.829808,
    "reliability": 0.406118,
    "area_fraction": 0.518466,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     946,
     856,
     996,
     990
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.761987,
    "reliability": 0.921661,
    "area_fraction": 0.004784,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `genimage__Midjourney__303_midjourney_198__q95`
- 重点原因：C→D 标签/正确性/PIM调用变化（非重点清单）
- 真值：总体/局部 = `Fake/Not tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.0227 极低；c1 0.6783/0.1114、c2 0.6375/0.1589、c3 0.5428/0.299 均响应<.75且可靠性极低；原图自然、无具体未决疑点，按策略2 可结束 Not tampered。PIM 调用发生在第二次 LAST CHECK candidate_exclusion（仅 allowed pim）之后，主因是 Not-tampered 候选复核机制/未用工具压力，非具体未决疑点；模型理由“为复核高响应候选 c1,c2,c3”与实际候选低响应/极低可靠不符。）；首调分诊=`no_specific_local_doubt`。
- **A**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/9；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion)`。
- **C**：最终 `Fake/Not tampered`（总✓=True，局✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/9；首次 finish 前 `probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion)`。
- **D**：最终 `Fake/Uncertain`（总✓=True，局✓=False，both✓=False）；调用顺序 `probe`；首调 `probe`；专家调用/模型轮次 1/5；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **D 采纳摘要**：强 TruFor 候选=False（采纳 0，未采纳 0，否决类=`{}`）；双专家同区候选=0（采纳 0）；PIM 新/重定位候选=0；PIM 未确认降级疑点=0；误引用疑点=0；低 PROBE 冲突措辞=False。
- **D 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由状态=`consistent`。

**D 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一只橙色甲虫停在粉白色穗状花序上，背景为模糊的绿色草丛。甲虫形态清晰，翅膀、触角、足部细节可见，与花序接触处有自然阴影。花序结构细密，背景虚化符合浅景深效果。整体光照均匀，色彩自然，无明显AI生成或局部编辑痕迹。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 判断整体真伪。 </planning> <call_probe></call_probe>
```

**D 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回全局 AI 生成概率 0.9998（raw_band 高，[0.8,1.0]），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查尚未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。 </reasoning> <finish_investigation> Overall truth: PROBE 返回高分（0.9998，raw_band 高），支持整图 AI 生成嫌疑，但未排除局部编辑。Local content editing: 无有效局部测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。Concrete unresolved doubt: 无。Why ending: PROBE 已提供强全局证据，局部调查无有效测量且无可见疑点，AI 生成图可能含后期局部编辑但无证据支持，调查可结束。 </finish_investigation>
```

**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**

**D 组 PIM 调用理由（逐次）**
- 未调用 PIM。

**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**D 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回全局 AI 生成概率 0.9998（raw_band 高），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。整体裁决基于 PROBE 高分，但局部未测量，故整体为 Fake，局部为 Uncertain。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体AI生成嫌疑强（PROBE 0.9998，raw_band高），但无局部编辑证据，故整体判为假，局部状态为不确定。"} </verdict>
```

**D 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-9cd887aa4a",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.999782,
  "strength": 0.9998,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 }
]
```

## 8. 综合评价与边界
### 8.1 数值变化摘要
- 判断：总体判对 A 14/B 13/C 14/D 13（/16）；真图 FP A 0/B 1/C 0/D 0（/4）；总体弃权 A 2/B 2/C 2/D 3；局部正确 A 8/B 8/C 6/D 5；局部 Tampered 检出 A 4/B 4/C 2/D 4（/8）；未编辑局部 FP A 1/B 1/C 2/D 2（/8）；both A 8/B 7/C 6/D 5；mask-bbox IoU A 0.3256/B 0.3097/C 0.1288/D 0.3005；mask-pixel IoU A 0.2768/B 0.2512/C 0.1014/D 0.241。
- 局部证据采纳（D）：强 TruFor 候选样本 6 个（编辑 3/未编辑 3），其中被采纳样本 4 个（编辑 2/未编辑 2），未采纳样本 3 个（编辑 1/未编辑 2）；未采纳原因分类 {'other_or_unclear': 2, 'concrete_same_region_counterevidence': 1}。双专家同区候选 7 个（采纳 4）；PIM 新/重定位候选 18 个（采纳 2，未采纳 16，定位改善 1）；PIM 未确认降级疑点 0 个；误引用疑点样本 3 个/3 句；低 PROBE 冲突措辞样本 0 个（低 PROBE+局部 Tampered 且写冲突 0 个）。
- 保留收益（D）：首调分布 {'probe': 7, 'trufor': 7, 'pim': 2, None: 0}；首裁前两维均已测 C 3/16 → D 6/16；首裁前≥2专家 C 6/16 → D 11/16；主动补测 C 9 → D 16 次；LAST CHECK 返回调查 C 12 → D 6 次；专家调用 C 42 → D 40；PIM 样本 C 14/16 → D 14/16；格式重试 C 0 → D 0；截断 C 0 → D 0。
- 统一新口径文字-动作审计：B/C/D 五类计数 B={'negated_called_tool': 1, 'continue_needed_but_finished': 2, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 4}（总 7），C={'negated_called_tool': 0, 'continue_needed_but_finished': 8, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 1, 'measured_tool_reported_uncalled': 0}（总 9），D={'negated_called_tool': 0, 'continue_needed_but_finished': 5, 'sufficient_but_called_without_new_need': 0, 'planning_tool_mismatch': 0, 'measured_tool_reported_uncalled': 0}（总 5）。

### 8.2 C→D 逐图裁决与正确性变化
- `autosplice__44747__edited`（GT Fake/Tampered）：`Fake/Uncertain`[总✓=True,局✓=False] → `Fake/Tampered`[总✓=True,局✓=True]；顺序 `probe→trufor→pim` → `probe→trufor→pim`；D 采纳摘要：强TruFor 1/0，否决类={}，双专家同区 1/1，PIM事件 0(采纳0,定位改善0)。
- `eb_gen_024_cat__original`（GT Fake/Not tampered）：`Fake/Not tampered`[总✓=True,局✓=True] → `Fake/Uncertain`[总✓=True,局✓=False]；顺序 `probe→trufor→pim` → `probe→trufor→pim`；D 采纳摘要：强TruFor 0/1，否决类={'other_or_unclear': 1}，双专家同区 0/1，PIM事件 1(采纳0,定位改善0)。
- `eb_gen_024_cat__edited`（GT Fake/Tampered）：`Fake/Not tampered`[总✓=True,局✓=False] → `Fake/Uncertain`[总✓=True,局✓=False]；顺序 `pim→trufor→probe` → `pim→trufor→probe`；D 采纳摘要：强TruFor 0/0，否决类={}，双专家同区 0/0，PIM事件 3(采纳0,定位改善0)。
- `eb_gen_026_bird__edited`（GT Fake/Tampered）：`Fake/Uncertain`[总✓=True,局✓=False] → `Fake/Tampered`[总✓=True,局✓=True]；顺序 `probe→trufor→pim` → `trufor→pim`；D 采纳摘要：强TruFor 0/1，否决类={'concrete_same_region_counterevidence': 1}，双专家同区 0/1，PIM事件 1(采纳0,定位改善0)。
- `mnw__Real__DIV2K_valid_HR__0824__q95`（GT Real/Not tampered）：`Real/Not tampered`[总✓=True,局✓=True] → `Uncertain/Uncertain`[总✓=False,局✓=False]；顺序 `probe→trufor→pim` → `trufor→pim`；D 采纳摘要：强TruFor 0/0，否决类={}，双专家同区 0/0，PIM事件 1(采纳0,定位改善0)。
- `eb_gen_110_gecko__edited`（GT Fake/Tampered）：`Fake/Not tampered`[总✓=True,局✓=False] → `Fake/Uncertain`[总✓=True,局✓=False]；顺序 `probe→trufor→pim` → `probe→trufor→pim`；D 采纳摘要：强TruFor 0/0，否决类={}，双专家同区 0/0，PIM事件 0(采纳0,定位改善0)。
- `genimage__Midjourney__303_midjourney_198__q95`（GT Fake/Not tampered）：`Fake/Not tampered`[总✓=True,局✓=True] → `Fake/Uncertain`[总✓=True,局✓=False]；顺序 `probe→trufor→pim` → `probe`；D 采纳摘要：强TruFor 0/0，否决类={}，双专家同区 0/0，PIM事件 0(采纳0,定位改善0)。

### 8.3 重点案例与采纳/审计专题摘要（D）
- `autosplice__44747__edited`：C `Fake/Uncertain` → D `Fake/Tampered`（总✓ True→True，局✓ False→True）；D 调用 `probe→trufor→pim`；强 TruFor 采纳/未采纳 1/0（否决类 —）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 1/0。
- `autosplice__67476__edited`：C `Fake/Uncertain` → D `Fake/Uncertain`（总✓ True→True，局✓ False→False）；D 调用 `probe→trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 3(采纳0,定位改善1)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 1/0。
- `eb_gen_024_cat__edited`：C `Fake/Not tampered` → D `Fake/Uncertain`（总✓ True→True，局✓ False→False）；D 调用 `pim→trufor→probe`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 3(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 1；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `eb_gen_026_bird__edited`：C `Fake/Uncertain` → D `Fake/Tampered`（总✓ True→True，局✓ False→True）；D 调用 `trufor→pim`；强 TruFor 采纳/未采纳 0/1（否决类 {'concrete_same_region_counterevidence': 1}）；PIM 新候选 1(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 1；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `eb_gen_026_bird__original`：C `Fake/Tampered` → D `Fake/Tampered`（总✓ True→True，局✓ False→False）；D 调用 `trufor→pim→probe`；强 TruFor 采纳/未采纳 1/0（否决类 —）；PIM 新候选 2(采纳1,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `genimage__SD15__836_sdv5_00039__q95`：C `Fake/Tampered` → D `Fake/Tampered`（总✓ True→True，局✓ False→False）；D 调用 `probe→trufor`；强 TruFor 采纳/未采纳 1/1（否决类 {'other_or_unclear': 1}）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 1/0。
- `autosplice__51724__authentic`：C `Uncertain/Uncertain` → D `Uncertain/Uncertain`（总✓ False→False，局✓ False→False）；D 调用 `pim→trufor→probe`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `autosplice__51724__edited`：C `Fake/Uncertain` → D `Fake/Uncertain`（总✓ True→True，局✓ False→False）；D 调用 `trufor→pim→probe`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 3(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `mnw__Real__DIV2K_valid_HR__0824__q95`：C `Real/Not tampered` → D `Uncertain/Uncertain`（总✓ True→False，局✓ True→False）；D 调用 `trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 1(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：C `Uncertain/Uncertain` → D `Uncertain/Uncertain`（总✓ False→False，局✓ False→False）；D 调用 `trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `columbia__canonxt_kodakdcs330_sub_19__edited`：C `Fake/Tampered` → D `Fake/Tampered`（总✓ True→True，局✓ True→True）；D 调用 `trufor→pim`；强 TruFor 采纳/未采纳 1/0（否决类 —）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `autosplice__55762__edited`：C `Fake/Tampered` → D `Fake/Tampered`（总✓ True→True，局✓ True→True）；D 调用 `trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 3(采纳1,定位改善0)；PIM未确认降级疑点 False；误引用疑点 1；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `eb_gen_110_gecko__edited`：C `Fake/Not tampered` → D `Fake/Uncertain`（总✓ True→True，局✓ False→False）；D 调用 `probe→trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 0(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。
- `mnw__Real__DIV2K_valid_HR__0858__q95`：C `Real/Not tampered` → D `Real/Not tampered`（总✓ True→True，局✓ True→True）；D 调用 `probe→trufor→pim`；强 TruFor 采纳/未采纳 0/0（否决类 —）；PIM 新候选 1(采纳0,定位改善0)；PIM未确认降级疑点 False；误引用疑点 0；低PROBE冲突措辞 False；D 审计 strict/planning 0/0。

### 8.4 总体评价、典型改善/退化与建议
- **局部证据采纳与融合明显改善。** 按 bbox/候选ID 实际采纳口径，强 TruFor 候选采纳 B 2/7、C 2/7 → D 4/7；强 TruFor 因仅自然外观/无可见痕迹被否决 B 1、C 1 → D 0；双专家有效同区候选采纳 B 3/7、C 1/6 → D 4/7。典型：`44747` 由 Fake/Uncertain→Fake/Tampered（TruFor c1 0.903/0.814 与 PIM c1 0.918 同区，不再因肉眼无可见编辑痕迹否决）；`026 edited` 由 Fake/Uncertain→Fake/Tampered，正确用右下角“Imagen”水印作为具体同区反证排除强候选 c2，同时保留鸟形区域的局部编辑判断；局部 Tampered 检出 2/8→4/8，mask-bbox/pixel IoU .1288/.1014→.3005/.2410（恢复至接近 B 的 .3097/.2512）。
- **但存在明确退化/遗留问题，整体质量未超 B/C 基线。** 总体判对 14→13（0824 由 Real/Not tampered 变为 Uncertain/Uncertain：首调从 PROBE 改为 TruFor，未测整体且局部证据冲突，并出现一次重复 PIM 请求被跳过）；局部正确 6→5（收益 44747/026 edited，损失 024 original/0824/Midjourney 303）。`024 original` 由 Fake/Not tampered→Fake/Uncertain：强 TruFor c2（0.762/0.922）与 PIM 0.687 同区，但模型称“无具体可见结构解释”而未识别真实 Imagen 水印，也未按强候选规则采纳；`Midjourney 303` 仅调用 PROBE、两次 finish 均未测局部（新审计 2 条 continue-needed）而变 Uncertain。未编辑局部 FP 仍 2/8：`026 original` 与 `SD15` 仍误报 Tampered，其中 `026 original` 把实际水印区域强候选（TruFor 0.889/0.656 + PIM 0.818）采纳为编辑，说明“实际结构匹配”仍不稳定；`SD15` 则由强 TruFor 候选（0.776/0.650）按新规则直接采纳造成 FP（C 已有 FP，D 未改善）。
- **PIM 更准确定位仍未采纳；误差/误引用仍可见。** `67476` 的 PIM c2 扩展 bbox [43,127,930,889] 相对 TruFor c1 [51,313,566,573] GT mask 像素 IoU .592 vs .247（bbox 亦明显更好），但 PIM 响应 .850<.90、TruFor 可靠性 .414<.60，最终仍 Fake/Uncertain，定位改善未转化为局部 Tampered。严格离线分数/峰值审计在 D 发现 3 样本 3 句疑点：`024 edited` 把 TruFor 图级原始分 0.5006 当作局部响应（候选区域响应实为 .799/.788/.763）；`026 edited` 与 `55762` 将 PIM 峰值 .9725/.722 当作区域平均响应（候选 mean 实为 .806/.589）；C 也有 2 例（110 gecko、51724 edited）。PIM 未同区确认导致强 TruFor 降级 D 为 0（B1/C1）；低 PROBE 与局部 Tampered 冲突措辞 D 0（B1/C0），但 D 中 3aac 等低 PROBE 样本本身未进入局部 Tampered，0 计数不代表该方向已被充分验证。
- **文字-动作审计新口径与工程稳定性。** 严格矛盾（①②③⑤）B 7 / C 8 / D 5；planning 不一致 B0/C1（0824 planning 写 PROBE 实调 TruFor）/D0。D 的 5 条严格事件均为“局部调查尚未测量/未测量”后 finish（44747、67476、SD15、Midjourney×2），无“明确无需调用却调用”“称已测未调用”“证据充分仍无新需求调用”；旧 §14.150 报告口径仅 B2/C0，新口径重算同一批记录 B7/C8，补出旧脚本漏检的 continue-needed 与未调用声明。工程侧 D 16/16 完成、0 failures、0 校验失败/标签冲突、synthesis 16/16、格式重试/截断 0/0，专家调用 C 42→D 40、轮次 112→97、输入/输出 token 2,204,613/45,778 → 2,001,880/38,727、端到端均值/P95 183.7538/290.9 → 158.6137/244.3152 s；保留收益：明确局部疑点4张局部首调 3/4→4/4，首裁前≥2专家 6→11，主动补测 9→16，LAST CHECK 返回 12→6，单/双/三专家 1/4/11→1/6/9，PIM 调用 14→14；清晰局部疑点局部首调改善的代价是 0824 等非清晰样本也更容易首调 TruFor/PIM。
- **结论与建议：** D 在“强/双专家局部证据采纳、自然外观不再否决强证据、正式裁决证据关系、停止/成本与审计口径”上有可验证改善，但 16 图总体/局部正确率下降、未编辑局部 FP 未降、水印识别与图级/峰值引用仍不稳定、PIM 更准确扩展定位仍未采纳；本轮完成后停止等待审核，不建议据此直接扩剩余44或合并 main。下一轮若继续，应聚焦具体可见结构（尤其水印/logo）的验证与排除一致性、禁止把图级分数/峰值写成区域响应、以及局部未测 finish 的覆盖/停止修正，再考虑扩量；本轮未改首调/停止/权限/预算/阈值/专家/提取/快判/synthesis，也未新增控制器拦截或自动改判。
- 边界：本轮只改收到局部专家证据后的深判解读/正式裁决证据关系提示、证据包 deep-only 说明与离线审计脚本；未改 §14.150 首调/停止/状态/权限/LAST CHECK/预算、专家模型/阈值/候选提取、控制器拦截或标签校验、快判、独立 synthesis。审计只做离线统计，未添加任何运行时拦截、重试或自动改判。未扩展剩余 44 张、未合并 main、未开展 SFT 或 200 图复测。
- 逐图完整原始 MLLM 输出、LAST CHECK 反馈、专家证据摘要：`analysis/cases.json`；逐图字段：`analysis/per_image_16.json`、`analysis/per_image_16.csv`；逐候选采纳：`analysis/candidate_adoption_table.csv/json`；采纳原始片段：`analysis/adoption_cases.json`；修改前后提示原文：`analysis/prompts/` 与 `analysis/evidence_*.txt`；提示/证据包统计：`analysis/prompt_comparison.json`、`analysis/evidence_pack_comparison.json`。
