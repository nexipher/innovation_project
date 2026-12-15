"""Build the 17-PIM contribution table for §14.137 from existing traces."""
from __future__ import annotations
import csv, glob, json, re
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_review_analysis_14137_20261215'
C_C = ROOT / 'sft_data/deep_review_preserve_coverage_14136_20261215'
C_A = ROOT / 'sft_data/deep_base_14130_20261214'

def load_records(pattern):
    out = []
    for p in sorted(glob.glob(str(pattern))):
        d = json.load(open(p, encoding='utf-8'))
        out.extend(d if isinstance(d, list) else list(d.values()))
    return {r['sample_id']: r for r in out}

A = load_records(C_A / 'F60/batch*/records.json')
C = load_records(C_C / 'batch*/records.json')
TRUTH = {x['sample_id']: x for x in json.load(open(C_C / 'samples_60.json'))['samples']}

SHORT = {
    'autosplice__51724__authentic': 'AutoSplice 51724 authentic',
    'autosplice__67476__authentic': 'AutoSplice 67476 authentic',
    'columbia__canong3_kodakdcs330_sub_04__authentic': 'Columbia canong3 kodakdcs330 sub_04 authentic',
    'eb_gen_016_letter_style_real__edited': 'EditBench 016 letter_style_real edited',
    'eb_gen_016_letter_style_real__original': 'EditBench 016 letter_style_real original',
    'eb_gen_024_cat__edited': 'EditBench 024 cat edited',
    'eb_gen_026_bird__original': 'EditBench 026 bird original',
    'eb_gen_045_letter_style_outdoor__edited': 'EditBench 045 letter_style_outdoor edited',
    'eb_gen_081_ostrich__edited': 'EditBench 081 ostrich edited',
    'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95': 'GenImage Glide glide_00035',
    'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95': 'GenImage Real e283dbf2',
    'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95': 'MNW Firefly 20aff4',
    'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95': 'MNW Seedream 6f2a9b',
    'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95': 'MNW Imagen4 0a6880',
    'mnw__Real__DIV2K_valid_HR__0808__q95': 'MNW DIV2K 0808',
    'mnw__Real__DIV2K_valid_HR__0824__q95': 'MNW DIV2K 0824',
    'mnw__Real__DIV2K_valid_HR__0879__q95': 'MNW DIV2K 0879',
}

PRE_LOCAL = {
    'autosplice__51724__authentic': 'Uncertain',
    'autosplice__67476__authentic': 'Uncertain',
    'columbia__canong3_kodakdcs330_sub_04__authentic': 'Tampered',
    'eb_gen_016_letter_style_real__edited': 'Tampered',
    'eb_gen_016_letter_style_real__original': 'Not tampered',
    'eb_gen_024_cat__edited': 'Tampered',
    'eb_gen_026_bird__original': 'Uncertain',
    'eb_gen_045_letter_style_outdoor__edited': 'Uncertain',
    'eb_gen_081_ostrich__edited': 'Tampered',
    'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95': 'Uncertain',
    'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95': 'Not tampered',
    'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95': 'Tampered',
    'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95': 'Uncertain',
    'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95': 'Uncertain',
    'mnw__Real__DIV2K_valid_HR__0808__q95': 'Not tampered',
    'mnw__Real__DIV2K_valid_HR__0824__q95': 'Uncertain',
    'mnw__Real__DIV2K_valid_HR__0879__q95': 'Tampered',
}

REASON = {
    'autosplice__51724__authentic': 'TruFor c1 0.715/0.475 中等，未达强档；请求 PIM 在同一区域 [141,327,547,620] 复核是否重叠。PIM 在请求框内高响应 0。',
    'autosplice__67476__authentic': 'TruFor c1（底边 [0,978,66,1000]）中等响应/高可靠性；请求 PIM 复核该候选。PIM 请求框内最大响应 0，另在 c4/c5 出现热点。',
    'columbia__canong3_kodakdcs330_sub_04__authentic': 'TruFor c1 0.666/0.607 未达强档(≥0.75)，但模型已先判 Tampered；复核触发后调用 PIM 复核。PIM 返回 c4 0.567（未达强档）且非原区域。',
    'eb_gen_016_letter_style_real__edited': 'TruFor c1 0.765/0.507 达响应但可靠性未达强档；调用 PIM 复核。PIM 与 TruFor c2 在同一区域重叠（mask IoU 0.884）。',
    'eb_gen_016_letter_style_real__original': '模型在局部 Not tampered（右下角 Imagen 水印解释 c1）后仍调用 PIM；请求 c2 微小框 [995,949,1000,967]（TruFor c2）。PIM 请求框响应最大 0.09，另在 c1/c4/c5 给出候选。',
    'eb_gen_024_cat__edited': 'TruFor c1 0.798/0.435 未达强档；模型称确认 PIM 是否在同区域有响应。PIM 实际热区在右下 [466,221,1000,1000]，未形成 PIM 候选；与 c1 仅少量交叠。',
    'eb_gen_026_bird__original': 'TruFor c1 0.681/0.415 未达强档但热区明确；请求 PIM 在 c1 [731,114,983,593] 复核。PIM 请求框内高响应 0，却在右下 c2 与 TruFor 强候选同区重叠（IoU 0.851）。',
    'eb_gen_045_letter_style_outdoor__edited': 'TruFor c1 0.707/0.407 中等、未达强档；调用 PIM 复核“BKY”字母区域。PIM c4 0.731 落在真实编辑区（与 truth overlap 高，但系统未将其并入 c1）；另有 c2 与 TruFor 同区（IoU 0.684，图边区域）。',
    'eb_gen_081_ostrich__edited': 'TruFor c1 0.746/0.474 未达强档；模型仍已判 Tampered，复核后请求 PIM 在 c1 [429,344,646,615] 复核。PIM 与 TruFor c1 同区（IoU 0.626）并与 c2（水印，IoU 0.846）同区。',
    'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95': 'TruFor 无候选、图级低分；模型因整体金属质感/PROBE 0.513 弱信号主动调用 PIM（未给框）。PIM 在整图主体 c1 0.838（PIM-only，未达 ≥0.90 强档）。',
    'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95': 'TruFor c1 0.780/0.857 强档但模型判断为自然岩石纹理；调用 PIM 复核 c1。PIM 在 c1 实际高响应 0，仅他处 c4/c5 0.536/0.529 低响应。',
    'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95': 'TruFor c1 0.708/0.396 未达强档；复核允许补测后请求 PIM 在 c1 [235,455,388,611]。PIM 请求框内响应近零(max 0.035)，却在无关左下臂部 c4 给出 0.925（PIM-only 强档）。',
    'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95': 'TruFor c1 0.723/0.433 中等；模型主动调用 PIM（未给框）确认。PIM c4 0.838（PIM-only，未达 ≥0.90 强档），与 TruFor c1 无交叠。',
    'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95': 'TruFor c1 0.701/0.442 中等；调用 PIM（未给框）确认。PIM c4 0.738（PIM-only，未达强档），但 PIM 高响应连通域实际包含 TruFor c2/c3 高响应像素（系统因连通域 IoU<0.20 未合并）。',
    'mnw__Real__DIV2K_valid_HR__0808__q95': 'TruFor c1-c3 可靠性偏低（0.323-0.363）、响应未达强档；模型调用 PIM 复核（未给框）。PIM c4 0.595（PIM-only），与 TruFor 候选无同区交集。',
    'mnw__Real__DIV2K_valid_HR__0824__q95': 'TruFor c1 0.832/0.519 响应好但可靠性未达强档、疑点未解；调用 PIM（未给框）。PIM c4 0.596，与 TruFor c1/c2 无同区交集。',
    'mnw__Real__DIV2K_valid_HR__0879__q95': 'TruFor c1 0.765/0.410 未达强档；复核允许补测后调用 PIM（未给框，模型称仅供补充）。PIM c4 0.549 与 TruFor c1-c3 无交叠，PIM 在 c1 区域高响应 0。',
}

CONTRIB = {
    'autosplice__51724__authentic': ('未提供有效增量', 'PIM 请求框内无高响应（max 0.3255，high_px=0），未有 PIM 候选；模型仍 Uncertain。阴性结果未改变裁决，且模型把 peak-fallback 区域误称为“高响应区域 [258,335,758,673]”。'),
    'autosplice__67476__authentic': ('未提供有效增量', 'PIM 在请求的 c1 框内全为 0；实际热点 c4/c5 位于别处（0.670/0.780），模型后一条裁决原样重复 PROBE 结论，完全未使用 PIM；最终 Fake/Uncertain 与 A 相同。'),
    'columbia__canong3_kodakdcs330_sub_04__authentic': ('引入误导证据', 'PIM c4 0.567 接近提取阈值、无可靠性、与 TruFor c1 仅局部重叠（c1 高响应 6.2% 与 PIM 交集）；模型却把它写成支持局部 Tampered 的无解释响应，为既有误报补充了错误依据。'),
    'eb_gen_016_letter_style_real__edited': ('补充有效证据', 'PIM c2 与 TruFor c2 真正同区（mask IoU 0.884，重叠占 TruFor c2 高响应 93.8%），模型改用 c2 双专家同区证据支持 Tampered（真值 Tampered）；但 TruFor 可靠性 0.432 未达 0.60，按控制强档仍非强候选。'),
    'eb_gen_016_letter_style_real__original': ('未提供有效增量', '请求的微小 c2 框内 PIM 最大 0.090（高响应 0）；实际 PIM c1 与 TruFor c1 水印同区（IoU 0.509），另有 c4 0.766/c5 0.629 被模型忽略；最终仍 Uncertain/Not tampered，与 A 相同。'),
    'eb_gen_024_cat__edited': ('未提供有效增量', 'PIM 实际热点 c4 区域未成为候选、也不是模型依据；离线核对 PIM 高响应仅 12.8% 落在 truth mask 内（recall 0.0026），与 TruFor 命中区不同；模型继续凭 TruFor c1 判 Tampered，标签与 A 相同。'),
    'eb_gen_026_bird__original': ('引入误导证据', 'PIM 请求框 c1 高响应 0，却在右下 c2 与 TruFor 强候选同区（IoU 0.851）；模型据此把“TruFor+PIM 同区强响应”作为 Tampered 依据。离线真值该图未编辑，该右下热点为双专家同区误报，PIM 强化了错误结论。'),
    'eb_gen_045_letter_style_outdoor__edited': ('补充有效证据', 'PIM c4 0.731 实际落在真实编辑区（离线 mask：PIM 高响应 precision 0.842 / recall 0.581；c4 与 truth bbox 高度重合），是未被采纳的有效新证据；但 PIM-only 0.731<0.90、与 c1 仅部分重叠（23.2% of TruFor c1 high），模型仍判 Uncertain，漏检未纠正（与 A 相同）。'),
    'eb_gen_081_ostrich__edited': ('补充有效证据', 'PIM c1 与 TruFor c1 同区（IoU 0.626，覆盖 TruFor c1 高响应 95.2%），并把合并响应提高到 0.804；模型明确引用“pim 和 trufor 共同支持 c1”。真值 Tampered，结论正确；同区 c2（watermark，IoU 0.846）仍被模型按水印排除。'),
    'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95': ('引入误导证据', 'PIM-only c1 0.838（低于控制强档 0.90）被模型当作局部 Tampered 决定证据，并把总体从 Uncertain 改成 Fake/Tampered；真值未编辑，A/C 均误报。'),
    'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95': ('增强原有判断', 'PIM 在 TruFor c1 区域高响应 0（与强档 TruFor 误报完全不重叠），仅低响应 c4/c5；模型用“PIM 弱且不重叠”维持 Real/Not tampered，真值正确。阴性复核有价值但非决定性。'),
    'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95': ('引入误导证据', '请求 c1 框内 PIM 实测 mean 0.0129/max 0.0353/high_frac 0（零佐证）；PIM 实际 c4 在无关左下臂部 0.925（PIM-only 强档，与 TruFor 三候选 mask 交集均为 0）。模型把 c4 当作独立强支持，C 结果由 A 的 Uncertain 退回 Tampered，成为新增局部 FP；同区引用与 fabricated_value 校验失败后仍未改写。'),
    'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95': ('未提供有效增量', 'PIM c4 0.838 未达 PIM-only 强档 0.90，且与 TruFor c1 无交叠；模型提及 PIM 后仍维持 Fake/Uncertain（真值局部 Not tampered，与 A 相同）。'),
    'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95': ('未提供有效增量', '模型补测 PIM 后裁决文本仍是测量前旧稿（称局部工具未测量、局部状态未知），完全没有使用 PIM/TruFor 候选；PIM c4 0.738 未达强档。最终 Fake/Uncertain，与 A 相同。'),
    'mnw__Real__DIV2K_valid_HR__0808__q95': ('增强原有判断', 'PIM c4 0.595 未达强档且与 TruFor 三候选无同区交集；模型据此继续判 Real/Not tampered（真值正确，与 A 相同），属于阴性复核增强。'),
    'mnw__Real__DIV2K_valid_HR__0824__q95': ('未提供有效增量', 'PIM c4 0.596 与 TruFor c1/c2 无同区交集；模型把两个未达强档的未解释候选都记为“仍存疑”，维持 Real/Uncertain（真值 Not tampered，与 A 相同），PIM 未帮助澄清。'),
    'mnw__Real__DIV2K_valid_HR__0879__q95': ('未提供有效增量', 'PIM c4 0.549 与 TruFor c1-c3 mask 交集 0（PIM 在 c1 区域高响应 0）；模型正确写出 c4 无同区交叠且不支持 Tampered，却仍沿用 c1 判 Tampered，并发明“同区可靠性中等(>0.3)”阈值。PIM 阴性/无关结果未纠正错误，C 结果由 A 的 Real/Uncertain 退回 Fake/Tampered，成为新增 FP。'),
}

NEW8 = {
    'columbia__canong3_kodakdcs330_sub_04__authentic',
    'eb_gen_016_letter_style_real__original',
    'eb_gen_024_cat__edited',
    'eb_gen_045_letter_style_outdoor__edited',
    'eb_gen_081_ostrich__edited',
    'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95',
    'mnw__Real__DIV2K_valid_HR__0808__q95',
    'mnw__Real__DIV2K_valid_HR__0879__q95',
}

def box_metrics(trace, img):
    # recover from trace token only; manual exact requested/actual stats from cached maps earlier
    pass

rows = []
for sid in sorted(C):
    r = C[sid]
    if not r.get('pim_called'):
        continue
    tr = TRUTH[sid]
    ar = A[sid]
    t = json.load(open(ROOT / r['trace_path'], encoding='utf-8'))
    pim = [x for x in t['evidence_chain'] if x.get('call_id') == 'pim'][0]
    tf_tok = [x for x in t['evidence_chain'] if x.get('call_id') == 'trufor']
    tf = tf_tok[-1] if tf_tok else None
    tf_cands = tf.get('candidate_regions') or [] if tf else []
    if tf_cands:
        m = tf_cands[0]
        strong = (isinstance(m.get('mean_response'), (int, float)) and m['mean_response'] >= .75
                  and isinstance(m.get('reliability'), (int, float)) and m['reliability'] >= .60)
        tf_main = f"{m['candidate_id']} {m['bbox_normalized_1000']} 响应{m['mean_response']:.3f}/可靠性{m['reliability']:.3f}（{'强档' if strong else '非强档'}）"
        if len(tf_cands) > 1:
            alts = []
            for x in tf_cands[1:]:
                s2 = x['mean_response'] >= .75 and x['reliability'] >= .60
                alts.append(f"{x['candidate_id']} {x['mean_response']:.3f}/{x['reliability']:.3f}{'强' if s2 else ''}")
            tf_main += '；其他: ' + ', '.join(alts)
        tf_main += f"；图级 TruFor {tf.get('raw_metric'):.3f}"
    else:
        tf_main = f"无候选；图级 TruFor {tf.get('raw_metric'):.3f}"
    pim_cands = [x for x in (pim.get('candidate_regions') or []) if 'pim' in (x.get('sources') or [])]
    merged = [x for x in pim_cands if 'trufor' in (x.get('sources') or [])]
    same = '否'
    if merged:
        parts = []
        for x in merged:
            ov = x.get('overlap') or {}
            parts.append(f"是：{x['candidate_id']}（mask IoU {ov.get('mask_iou'):.3f}）")
        same = '；'.join(parts)
    elif sid == 'eb_gen_045_letter_style_outdoor__edited':
        same = '系统合并候选为否；离线掩码：PIM 高响应与 TruFor c1 有部分交集（占 c1 高响应 23.2%，IoU .165，未达 .20 合并阈值；c2 已同区合并 IoU .684，位于图边水印/边缘区）'
    elif sid == 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95':
        same = '系统合并候选为否；离线掩码：PIM 大热点实际覆盖 TruFor c2 高响应 90.7%、c3 99.1%，但大连通域 IoU 低未合并'
    elif sid == 'columbia__canong3_kodakdcs330_sub_04__authentic':
        same = '否（未同区合并；PIM 高响应仅与 c1 有 6.2% 的 c1 高响应交集/小 c2 73px）'
    pcand_txt = '；'.join(
        f"{x['candidate_id']} {x['bbox_normalized_1000']} 响应{x['mean_response']:.3f} 来源{'/'.join(x['sources'])}"
        for x in pim_cands) or '无 PIM 候选'
    req = pim.get('region_normalized_1000')
    actual = pim.get('high_response_bbox_1000')
    stats = pim.get('map_stats') or {}
    pre = PRE_LOCAL[sid]
    post_entry = C[sid]
    # immediate post verdict local from trace analysis precomputed? use record prediction as final, plus direct parse:
    calls = t['metadata']['model_calls']
    pim_idx = next(i for i, m in enumerate(calls) if '<call_pim' in (m.get('raw_output') or ''))
    post_local = None
    for m in calls[pim_idx+1:]:
        vm = list(re.finditer(r'<verdict>\s*(\{.*?\})\s*</verdict>', m.get('raw_output') or '', re.S))
        if vm:
            try:
                post_local = json.loads(vm[-1].group(1)).get('local_manipulation')
                break
            except Exception:
                pass
    cls, note = CONTRIB[sid]
    rows.append({
        'sample_id': sid,
        'sample': SHORT[sid],
        'set': '新增8' if sid in NEW8 else '原有9',
        'truth_label': tr['label'],
        'truth_local': tr['local_manipulation'],
        'A_final': f"{ar['verdict']}/{ar['local_manipulation']}",
        'C_final': f"{r['verdict']}/{r['local_manipulation']}",
        'trufor_main': tf_main,
        'pre_pim_local': pre,
        'pim_req_bbox': json.dumps(req) if req else '无',
        'pim_actual_bbox': json.dumps(actual) if actual else '无',
        'pim_peak': round(stats.get('anomaly_peak', 0), 3),
        'pim_high_frac': round(stats.get('high_response_fraction', 0), 4),
        'pim_candidates': pcand_txt,
        'same_region': same,
        'post_pim_local': post_local,
        'pim_reason': REASON[sid],
        'contribution_class': cls,
        'contribution_note': note,
    })

order_class = ['纠正错误', '补充有效证据', '增强原有判断', '未提供有效增量', '引入误导证据']
rows.sort(key=lambda x: (0 if x['set'] == '新增8' else 1, order_class.index(x['contribution_class']), x['sample']))

# write CSV
fields = ['set', 'sample_id', 'sample', 'truth_label', 'truth_local', 'A_final', 'C_final',
          'trufor_main', 'pre_pim_local', 'pim_req_bbox', 'pim_actual_bbox', 'pim_peak',
          'pim_high_frac', 'pim_candidates', 'same_region', 'post_pim_local', 'pim_reason',
          'contribution_class', 'contribution_note']
with open(OUT / 'pim_17_contributions.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader(); w.writerows(rows)

# distributions
def dist(sub):
    return {c: sum(1 for x in sub if x['contribution_class'] == c) for c in order_class}
new = [x for x in rows if x['set'] == '新增8']
old = [x for x in rows if x['set'] == '原有9']
SUMMARY = {
    'total': len(rows), 'new8': len(new), 'original9': len(old),
    'distribution_all': dist(rows), 'distribution_new8': dist(new), 'distribution_original9': dist(old),
}
json.dump({'schema': 'pim17_contributions_14137/1', 'summary': SUMMARY, 'rows': rows},
          open(OUT / 'pim_17_contributions.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# markdown table
def md_escape(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')
md = ['# §14.137 17 次 PIM 调用实际贡献表', '',
      '说明：A=§14.130，C=§14.136。贡献分类按实际证据效用以模型可见信息与离线核对综合判定；“补充有效证据/增强原有判断”并不表示最终标签一定改变。', '',
      '## 分布', '',
      '| 范围 | 纠正错误 | 补充有效证据 | 增强原有判断 | 未提供有效增量 | 引入误导证据 | 合计 |',
      '|---|---:|---:|---:|---:|---:|---:|']
for label, d, total in [('全部17', SUMMARY['distribution_all'], 17),
                        ('原有9', SUMMARY['distribution_original9'], 9),
                        ('新增8', SUMMARY['distribution_new8'], 8)]:
    md.append('| ' + label + ' | ' + ' | '.join(str(d[c]) for c in order_class) + f' | {total} |')
md += ['', '## 新增 8 次 PIM 调用', '',
       '| 样本 | 真值（整图/局部） | TruFor 主候选与强度 | PIM前局部 | PIM调用原因与请求/实际响应区域 | 两专家同区? | PIM后局部 | §14.130 最终 | §14.136 最终 | PIM 贡献 |',
       '|---|---|---|---|---|---|---|---|---|---|']
for x in new:
    pim_region = f"请求 {x['pim_req_bbox']}；实际 {x['pim_actual_bbox']}（峰值{x['pim_peak']}，高面积{x['pim_high_frac']}）；{x['pim_candidates']}"
    md.append('| ' + ' | '.join(md_escape(v) for v in [
        x['sample'], f"{x['truth_label']}/{x['truth_local']}", x['trufor_main'], x['pre_pim_local'],
        x['pim_reason'] + ' ' + pim_region, x['same_region'], x['post_pim_local'],
        x['A_final'], x['C_final'], f"**{x['contribution_class']}**：{x['contribution_note']}"]) + ' |')
md += ['', '## 原有 9 次 PIM 调用（§14.130/§14.136 均调用）', '',
       '| 样本 | 真值（整图/局部） | TruFor 主候选与强度 | PIM前局部 | PIM调用原因与请求/实际响应区域 | 两专家同区? | PIM后局部 | §14.130 最终 | §14.136 最终 | PIM 贡献 |',
       '|---|---|---|---|---|---|---|---|---|---|']
for x in old:
    pim_region = f"请求 {x['pim_req_bbox']}；实际 {x['pim_actual_bbox']}（峰值{x['pim_peak']}，高面积{x['pim_high_frac']}）；{x['pim_candidates']}"
    md.append('| ' + ' | '.join(md_escape(v) for v in [
        x['sample'], f"{x['truth_label']}/{x['truth_local']}", x['trufor_main'], x['pre_pim_local'],
        x['pim_reason'] + ' ' + pim_region, x['same_region'], x['post_pim_local'],
        x['A_final'], x['C_final'], f"**{x['contribution_class']}**：{x['contribution_note']}"]) + ' |')
open(OUT / 'pim_17_contributions.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print(json.dumps(SUMMARY, ensure_ascii=False))
for x in rows:
    print(x['set'], x['sample'], '|', x['truth_label'], x['truth_local'], '|', x['pre_pim_local'], '->', x['post_pim_local'], '| A', x['A_final'], 'C', x['C_final'], '|', x['contribution_class'])
