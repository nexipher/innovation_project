"""Render the §14.137 offline HTML review page (relative asset paths only)."""
from __future__ import annotations
import html
import json
import os
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_review_analysis_14137_20261215'
DATA = json.load(open(OUT / 'analysis_data_14137.json', encoding='utf-8'))
PIM = json.load(open(OUT / 'pim_17_contributions.json', encoding='utf-8'))

E = lambda s: html.escape('' if s is None else str(s), quote=True)
ASSET = lambda name: f"assets/{name}"

def rel_from_out(path_rel):
    return os.path.relpath(ROOT / path_rel, OUT)

def badge(text, kind='neutral'):
    return f'<span class="badge {kind}">{E(text)}</span>'

def verdict_chip(v, label=''):
    cls = {'Fake': 'fake', 'Real': 'real', 'Uncertain': 'uncertain',
           'Tampered': 'tampered', 'Not tampered': 'nottampered'}.get(v, 'neutral')
    return f'{E(label)}<span class="chip {cls}">{E(v)}</span>'

def contrib_badge(c):
    cls = {'纠正错误': 'fix', '补充有效证据': 'good', '增强原有判断': 'ok',
           '未提供有效增量': 'none', '引入误导证据': 'bad'}.get(c, 'neutral')
    return f'<span class="badge {cls}">{E(c)}</span>'

def render_candidate_table(name, case):
    cands = case['candidates']
    metrics = case['metrics']['candidates']
    rows = []
    for cid, c in sorted(cands.items()):
        m = metrics.get(cid, {})
        src = '/'.join(c['sources'])
        rel = '—' if c.get('rel') is None else f"{c['rel']:.3f}"
        pim_extra = ''
        if 'pim_mean_rect' in m:
            pim_extra = (f"<br><small>PIM内 mean {m['pim_mean_rect']:.3f} / max {m['pim_max_rect']:.3f} / "
                         f"高响应 {m['pim_high_frac_rect']*100:.1f}% ({m['pim_high_px_in_box']} px)</small>")
        if 'trufor_mean_rect' in m:
            tf_extra = (f"<br><small>TruFor框内 mean {m['trufor_mean_rect']:.3f} / rel {m['trufor_reliability_rect']:.3f}"
                        + (f" / 高响应 {m['trufor_high_frac_rect']*100:.1f}% ({m['trufor_high_px_in_box']} px)" if 'trufor_high_frac_rect' in m else '')
                        + "</small>")
        else:
            tf_extra = ''
        rows.append(f"""<tr>
<td><b>{E(cid)}</b></td><td>{E(src)}</td><td><code>{E(c['bbox'])}</code></td>
<td>{c['mean']:.4f}{pim_extra}</td><td>{rel}{tf_extra}</td><td>{c['area']*100:.2f}%</td>
<td>{E(c['content'])}</td></tr>""")
    return """<table class="compact"><thead><tr>
<th>候选</th><th>来源</th><th>bbox [ymin,xmin,ymax,xmax] /1000</th><th>区域响应（token）</th><th>同区可靠性</th><th>面积</th><th>原图实际内容（人工核对）</th>
</tr></thead><tbody>""" + '\n'.join(rows) + '</tbody></table>'

def render_gallery(name, case, cfg):
    arts = case['artifacts']
    def fig(src, title, desc=''):
        if not src:
            return ''
        return f"""<figure><a href="{E(ASSET(src))}" target="_blank"><img src="{E(ASSET(src))}" loading="lazy"></a>
<figcaption><b>{E(title)}</b>{('<br>' + E(desc)) if desc else ''}</figcaption></figure>"""
    parts = []
    parts.append('<div class="gallery">')
    parts.append(fig(f"{name}_original_annotated.jpg", "原图 + 候选框 / 区域标注",
                     "蓝框=TruFor候选；绿框=PIM候选；橙色虚线=PIM请求框；青色虚线=PIM实际高响应bbox；洋红虚线/透明覆盖=truth mask（仅离线判定位）。短标签 c1/c2/c3/c4 对应下表。"))
    parts.append(fig(f"{name}_trufor_anomaly_full.jpg", "TruFor 异常图（全图，JET：蓝低红高）",
                     "带候选框/真值bbox（白框）叠加；由离线缓存 result.npz map 渲染。"))
    parts.append(fig(f"{name}_trufor_reliability_full.jpg", "TruFor 可靠性图（全图，JET：蓝低红高）",
                     "带候选框/真值bbox（白框）叠加；由缓存 result.npz conf 渲染。"))
    if cfg.get('pim_key'):
        parts.append(fig(f"{name}_pim_anomaly_full.jpg", "PIM 异常图（全图，JET：蓝低红高）",
                         "带 TruFor/PIM 候选框、PIM 请求框与实际高响应 bbox；由缓存 map.npz 渲染。"))
    if cfg.get('mask'):
        parts.append(fig(f"{name}_truth_mask.png", "Truth edit mask（真值，仅离线判断）", "白=编辑像素。"))
        parts.append(fig(f"{name}_truth_overlay.jpg", "Truth mask 叠加原图（离线查看）", "洋红=编辑区域；用于核对专家/候选定位，不进入模型输入。"))
        parts.append(fig(f"{name}_truth_authentic_vs_edited.png", "离线真值对照：真实原图（左） vs 编辑图（右）", "来自 AutoSplice Authentic 对照文件；仅离线审核使用，模型运行中未提供。"))
    parts.append('</div>')
    # model-visible artifacts
    mv = []
    mv_map = [
        ('model_visible_trufor_crop', '模型实收 TruFor 原图裁剪'),
        ('model_visible_trufor_anomaly', '模型实收 TruFor 异常图'),
        ('model_visible_trufor_reliability', '模型实收 TruFor 可靠性图'),
        ('model_visible_pim_crop', '模型实收 PIM 原图裁剪'),
        ('model_visible_pim_anomaly', '模型实收 PIM 异常图'),
    ]
    for key, title in mv_map:
        if arts.get(key):
            extra = ''
            layout = arts.get('trufor_crop_layout') if 'trufor' in key else arts.get('pim_crop_layout')
            if layout and ('crop' in key):
                extra = (f"交付画布 {layout.get('canvas_size')}，content_box {layout.get('content_box')}，"
                         f"内容像素区域 {layout.get('region_pixels')}（归一化 {layout.get('region_normalized_1000')}），"
                         f"region_source={layout.get('region_source')}；未叠加候选框。")
            if arts.get(key + '_x3'):
                extra += ' 原始交付尺寸很小；下方另附 3× 放大仅供人眼查看（模型当时收到的是原始小画布）。'
            mv.append(fig(arts[key], title, extra))
            if arts.get(key + '_x3'):
                mv.append(fig(arts[key + '_x3'], title + '（3× 放大，仅供审核查看）'))
    if mv:
        parts.append('<h4>模型当时实际收到的证据图（trace 原样文件）</h4><div class="gallery">' + '\n'.join(mv) + '</div>')
    # candidate crops
    crops = []
    for cid, c in sorted(cands_items(case)):
        f = f"{name}_crop_{cid}.png"
        if (OUT / 'assets' / f).exists():
            crops.append(fig(f, f"候选 {cid} 局部裁剪（{('/'.join(c['sources']))}）", c['content']))
    if crops:
        parts.append('<h4>候选区域局部裁剪（离线旁证，供审核查看；模型实际收到的是上面的整组裁剪面板）</h4><div class="gallery small">' + '\n'.join(crops) + '</div>')
    return '\n'.join(parts)

def cands_items(case):
    return case['candidates'].items()

def render_messages(messages, label, divergence_call=None):
    out = []
    for msg in messages:
        role = msg.get('role')
        if role in ('gpt', 'assistant'):
            ci = msg.get('call_index')
            mark = ''
            if divergence_call is not None and ci == divergence_call:
                mark = '<span class="badge warn">首次分歧点</span>'
            meta = (f"call {ci} · turn {msg.get('turn')} · mode {msg.get('protocol_mode')} · "
                    f"images_attached={msg.get('images_attached')} · prompt_chars={msg.get('prompt_chars')} · "
                    f"prompt_sha={msg.get('prompt_sha')}")
            out.append(f"""<div class="msg gpt"><div class="msghead">{E(label)} 模型输出 {mark}<span class="meta">{E(meta)}</span></div>
<pre class="raw">{E(msg.get('text'))}</pre></div>""")
        else:
            kind = msg.get('kind', '')
            text = msg.get('text', '')
            if kind == 'TASK':
                out.append(f"""<div class="msg user"><div class="msghead">用户初始任务</div><pre class="raw small">{E(text)}</pre></div>""")
            elif kind == 'EVIDENCE_JSON':
                summary = text[:220].replace('\n', ' ')
                out.append(f"""<details class="msg sys"><summary>证据 JSON 投递（点击展开全文） · {E(summary[:110])}…</summary><pre class="raw">{E(text)}</pre></details>""")
            elif kind == 'LAST_CHECK':
                out.append(f"""<div class="msg review"><div class="msghead">LAST CHECK 复核反馈（原始 System 文本）</div><pre class="raw">{E(text)}</pre></div>""")
            elif kind in ('EVIDENCE_CORRECTION', 'SAME_REGION_CORRECTION'):
                out.append(f"""<div class="msg correction"><div class="msghead">证据校验 / 同区引用核对反馈（原始 System 文本）</div><pre class="raw">{E(text)}</pre></div>""")
            elif kind == 'DEEP_LOCAL_HINT':
                out.append(f"""<details class="msg hint" open><summary>深判局部证据提示（原始 System 文本）</summary><pre class="raw">{E(text)}</pre></details>""")
            elif kind == 'LOCAL_REVIEW_HINT':
                out.append(f"""<details class="msg hint"><summary>局部证据复核提示（原始 System 文本）</summary><pre class="raw">{E(text)}</pre></details>""")
            elif kind == 'STATE':
                out.append(f"""<details class="msg state"><summary>会话状态（原始 System 文本）</summary><pre class="raw">{E(text)}</pre></details>""")
            else:
                out.append(f"""<details class="msg user"><summary>用户/系统消息（{E(kind or role)}）</summary><pre class="raw">{E(text)}</pre></details>""")
    return '\n'.join(out)

def render_trajectory(name, case, arm, divergence_call=None):
    a = case[arm]
    trace_rel = a['trace_rel']
    link = rel_from_out(trace_rel)
    notes = ''
    if arm == 'A':
        notes = 'A = §14.130（main 基线），LAST CHECK 只允许 final 重写，无 PIM。'
    else:
        notes = 'C = §14.136（本分支），复核权限统一后允许实质补测（normal）或用 final 重写；PIM 实际调用。'
    return f"""<div class="traj">
<div class="trajhead"><h4>{E(arm)}（{'§14.130' if arm == 'A' else '§14.136'}）完整可见对话 {E(notes)}</h4>
<a href="{E(link)}" target="_blank">原始 trace JSON（含完整 prompt_text）</a></div>
{render_messages(a['messages'], arm, divergence_call)}
</div>"""

def render_pim_focus_metrics(name, case):
    m = case['metrics']
    if 'mask_overlap' not in m and 'pim_in_requested_region' not in m:
        a = case['C']
        return f"""<div class="callout"><b>PIM 未调用。</b> call 序列 {' → '.join(str(x) for x in ['probe','trufor'])}；
        收结时 <code>callable_local_tools_at_close=['pim']</code>；未完成局部调查直接结案标记 false；无 candidate_exclusion 复核。
        模型理由摘录：44747 “PIM 尚未测量，但其热图需按同区内容判断，不能以无图级分数为由跳过”（随后仍直接结案）；41587 仅在 TruFor 前称无需调用局部工具，TruFor 后未说明跳过 PIM 理由。</div>"""
    lines = []
    req = case['config'].get('pim_requested')
    actual = case['config'].get('pim_actual_bbox1000')
    lines.append(f"<li><b>PIM 请求区域（模型 call_pim 文本）：</b><code>{E(req) if req else 'None（模型未给 bbox，<call_pim></call_pim>）'}</code></li>")
    lines.append(f"<li><b>PIM 实际高响应 bbox（归一化1000）：</b><code>{E(actual)}</code>；峰值 <b>{m['mask_overlap']['pim_peak']:.4f}</b> @ yx {m['mask_overlap']['pim_peak_norm1000_yx']}；PIM高响应像素 {m['mask_overlap']['pim_high_pixels']}（{m['mask_overlap']['pim_high_pixels']/(case['image_size_wh'][0]*case['image_size_wh'][1])*100:.2f}%）</li>")
    if 'pim_in_requested_region' in m:
        r = m['pim_in_requested_region']
        lines.append(f"<li><b>PIM 在请求框 [{E(r['bbox1000'])}] 内实测：</b> mean <b>{r['pim_mean']:.4f}</b>，max <b>{r['pim_max']:.4f}</b>，高响应像素 <b>{r['pim_high_pixels']}</b>（{r['pim_high_frac']*100:.2f}%）→ {'无任何高响应，请求区域零佐证' if r['pim_high_pixels']==0 else '有响应'} </li>")
    iou = m.get('bbox_iou_c4_vs_trufor', {})
    lines.append(f"<li><b>pim候选 c4 与 TruFor c1/c2/c3 的 bbox IoU：</b> {E(iou)}（全为 0 = 无同区 bbox 交叠）</li>")
    mo = m['mask_overlap']
    lines.append(f"<li><b>实际热区 mask 重叠：</b>TruFor 高响应 {mo['trufor_high_pixels']} px，PIM 高响应 {mo['pim_high_pixels']} px，交集仅 <b>{mo['intersection_high_pixels']} px</b>（mask IoU {mo['mask_iou']:.5f}；占 TruFor 高响应 {mo['trufor_high_intersect_pim_high_frac']*100:.3f}%，占 PIM 高响应 {mo['pim_high_intersect_trufor_high_frac']*100:.3f}%）</li>")
    cm = m['candidates']
    if 'c1' in cm:
        lines.append(f"<li><b>c1 区域内 PIM：</b> mean {cm['c1'].get('pim_mean_rect', float('nan')):.4f} / max {cm['c1'].get('pim_max_rect', float('nan')):.4f} / 高响应像素 {cm['c1'].get('pim_high_px_in_box', 0)}；<b>c4 区域内 TruFor：</b> mean {cm.get('c4', {}).get('trufor_mean_rect', float('nan')):.4f} / 高响应像素 {cm.get('c4', {}).get('trufor_high_px_in_box', 0)}</li>")
    return '<div class="callout"><ul>' + '\n'.join(lines) + '</ul></div>'

def render_focus(name, case):
    cfg = case['config']
    a = case['A']; c = case['C']
    truth = cfg['truth']
    metrics = case['metrics']
    title = cfg['title']
    a_final = f"{a['verdict']}/{a['local_manipulation']}"
    c_final = f"{c['verdict']}/{c['local_manipulation']}"
    out = [f'<section class="case" id="{name}">']
    out.append(f'<h2>{E(title)}</h2>')
    out.append(f"""<div class="verdictbar">
<div>真值：{verdict_chip(truth['label'], '整图')} {verdict_chip(truth['local'], '局部')}</div>
<div>A §14.130 最终：{verdict_chip(a['verdict'], '')} {verdict_chip(a['local_manipulation'], '')}</div>
<div>C §14.136 最终：{verdict_chip(c['verdict'], '')} {verdict_chip(c['local_manipulation'], '')}</div>
</div>""")
    out.append(f'<p class="note"><b>说明：</b>{E(cfg["notes"])}</p>')
    out.append('<h3>1) 原图 / 专家图 / truth mask / 模型实收证据图</h3>')
    out.append(render_gallery(name, case, cfg))
    out.append('<h3>2) 候选区域、响应/可靠性、面积与真实内容</h3>')
    out.append(render_candidate_table(name, case))
    out.append('<h3>3) PIM 实际响应 vs 原 TruFor 候选（离线量化核对）</h3>')
    out.append(render_pim_focus_metrics(name, case))
    # evidence delivery summary
    layout = case['artifacts'].get('trufor_crop_layout') or {}
    calls_meta = [(i, x) for i, x in enumerate(c['model_calls_meta'])]
    att = ', '.join(f"call{i}:{x.get('protocol_mode')}/{x.get('images_attached')}图" for i, x in calls_meta)
    out.append(f"""<h3>4) 证据投递核对</h3>
<ul>
<li>图像尺寸 {case['image_size_wh'][0]}×{case['image_size_wh'][1]}；模型调用与附图数：{E(att)}</li>
<li>TruFor 交付裁剪：region_source={E(layout.get('region_source'))}，region_pixels={E(layout.get('region_pixels'))}（归一化 {E(layout.get('region_normalized_1000'))}），crop_size={E(layout.get('crop_size'))}，canvas={E(layout.get('canvas_size'))}，content_box={E(layout.get('content_box'))}；深判模式由控制器固定 <code>region_arg=None</code>（忽略模型请求 bbox），且不叠加候选框。</li>
<li>候选 bbox 仅以证据 JSON/提示文本给出，裁剪面板只显示 anomaly_region 高响应区；专家图的完整画面/数值见上。</li>
</ul>""")
    # truth mask metrics
    if 'truth_mask' in metrics:
        tm = metrics['truth_mask']
        out.append(f"""<h3>5) 离线 truth mask 定位核对（仅用于评价专家定位，不进入模型输入）</h3>
<ul>
<li>truth mask bbox（y,x 归一化1000）：<code>{E(tm['bbox_norm1000'])}</code>；truth 像素 {tm['truth_pixels']}（{tm['truth_fraction']*100:.2f}% 图像）。</li>
<li>c1 bbox 与 truth bbox IoU：<b>{tm['c1_bbox_vs_mask_bbox_iou']:.4f}</b>；c1 rect 与 truth mask 像素 IoU：<b>{tm['c1_rect_vs_mask_pixels']['pixel_iou']:.4f}</b>（覆盖 truth {tm['c1_rect_vs_mask_pixels']['recall_truth']*100:.1f}%；c1 框内为 truth {tm['c1_rect_vs_mask_pixels']['precision']*100:.1f}%）。</li>
<li>TruFor 高响应 mask vs truth：像素 IoU <b>{tm['trufor_high_vs_mask']['pixel_iou']:.4f}</b>，precision {tm['trufor_high_vs_mask']['precision']*100:.1f}%，recall {tm['trufor_high_vs_mask']['recall_truth']*100:.1f}%；TruFor 高响应且可靠性≥0.6：像素 IoU <b>{tm['trufor_high_reliable_vs_mask']['pixel_iou']:.4f}</b>，precision {tm['trufor_high_reliable_vs_mask']['precision']*100:.1f}%，recall {tm['trufor_high_reliable_vs_mask']['recall_truth']*100:.1f}%。</li>
<li>c1 框内 TruFor 原始响应均值（框矩形估算）{tm['c1_box_trufor_mean_rect']:.3f}，高响应占比 {tm['c1_box_trufor_high_frac_rect']*100:.1f}%，truth 占比 {tm['c1_box_truth_fraction']*100:.1f}%。</li>
</ul>""")
    # cause analysis
    out.append('<h3>6) FP / miss 原因分析（专家 / 投递 / 模型 / 控制器）</h3>')
    out.append(case_analysis_html(name))
    # transcripts
    out.append('<h3>7) §14.130 (A) vs §14.136 (C) 实际模型对话、复核提示与最终判断</h3>')
    if case['raw_outputs_identical_A_C']:
        out.append('<div class="callout ok"><b>A 与 C 的 4 次模型 raw_output 逐字相同（4/4 calls）</b>；下面展示 C 完整对话，与 A 文本一致（仅 trace 元数据/审计字段不同），A、C 最终结论相同：Fake/Not tampered（41587 为 Real/Not tampered）。</div>')
        out.append(render_trajectory(name, case, 'C', divergence_call=None))
        out.append(f'<div class="callout">A 最终 verdict/report：<pre class="raw">{E(json.dumps({k: a.get(k) for k in ("verdict","local_manipulation","certainty","report","synthesis")}, ensure_ascii=False, indent=1))}</pre></div>')
    else:
        div = None
        for i in range(min(len(a['raw_outputs']), len(c['raw_outputs']))):
            if a['raw_outputs'][i] != c['raw_outputs'][i]:
                div = i; break
        out.append(f'<div class="callout warn"><b>首次模型输出分歧：call {div}</b>；call 0–{div-1} A/C raw_output 逐字相同。A call{div} 为 mode=final 仅重写；C call{div} 为 mode=normal 选择补测 PIM/继续。下面按 A、C 分开展示完整对话。</div>')
        out.append(render_trajectory(name, case, 'A', divergence_call=div))
        out.append(render_trajectory(name, case, 'C', divergence_call=div))
        out.append(f'<h4>最终 verdict / report</h4><div class="twocol"><div><b>A</b><pre class="raw">{E(json.dumps({k: a.get(k) for k in ("verdict","local_manipulation","certainty","report","synthesis")}, ensure_ascii=False, indent=1))}</pre></div><div><b>C</b><pre class="raw">{E(json.dumps({k: c.get(k) for k in ("verdict","local_manipulation","certainty","report","synthesis")}, ensure_ascii=False, indent=1))}</pre></div></div>')
    out.append('</section>')
    return '\n'.join(out)

def case_analysis_html(name):
    if name == '0879':
        return """<ul>
<li><b>专家自身响应：</b>TruFor c1 0.7645 响应明显但可靠性 0.4099（中等），按控制强档（≥0.75 且可靠性≥0.60）为<b>非强档</b>；c2/c3 更低；PIM c4 0.5495 on 天空/穹顶边缘，无可靠性，非强，与本候选不同区。</li>
<li><b>证据投递：</b>TruFor 裁剪为整栋建筑高响应区 [112,30,993,993]（1964×1648），不是 c1 门扇特写；模型文本把 c1 说成“建筑右侧穹顶下方”，实际 c1 是中央黑色雕花门扇；PIM 未给请求框，系统未向模型摘要“PIM 在 c1 内高响应 0.0%”。</li>
<li><b>模型理解：</b>自行发明“强响应且同区可靠性中等（&gt;0.3）即支持 Tampered”，忽略 LAST CHECK 明示的 .60 阈值；PIM 返回 c4 后正确写“无同区交叠、不支持 Tampered”，却仍维持 Tampered（确认偏误）；把“无具体结构解释”直接当充分证据而未核对强档；“0.3”自创阈值因证据中“占全图 0.3%”未被 fabricated_value 抓到。</li>
<li><b>控制器/规则：</b>A call4 final rewrite-only 让模型正确降级为 Uncertain；C call4 新权限允许 PIM 补测；补测后 <code>local_closing_check_sent</code> 一次性不重检，`strong_candidate_count=0` 的 Tampered 被接受（审计记录 no_strong_candidate_but_final_tampered=true 只读不阻断）；最终一致性 gate 只查 Tampered→Fake，overall Fake 满足便通过。</li>
<li><b>结论：</b>PIM 未支持原怀疑（零同区高响应），模型未错误跨区确认（明确写了 c4 不支持），核心是<b>忽略可靠性阈值+自创阈值+确认偏误</b>；控制器一次性 gate/证据校验漏报使错误保留。相对 A 的新 FP 由补测权限路径直接触发。</li>
</ul>"""
    if name == 'firefly':
        return """<ul>
<li><b>专家自身响应：</b>TruFor c1 0.7077/0.3957、c2 0.7204/0.4204、c3 0.7379/0.4467 均未达强档（均值&lt;0.75，可靠性&lt;0.60）；PIM 仅在自拍前景手臂/前臂皮肤大区给 c4 0.9248 PIM-only 强档（无可靠性图，内容为自然手臂+藤编栏杆/背景），属专家自身误响应。</li>
<li><b>证据投递：</b>模型请求 PIM 看 c1 脸部框 [235,455,388,611]，PIM 请求框内实测 mean 0.0129/max 0.0353/高响应 0（零佐证），实际热点 c4 在左下臂部 [767,74,1000,318]；系统提示仅给 PIM 自有 c4 与“无同区交叠”，未提供“请求框内 PIM 响应=0”的定量摘要；TruFor 裁剪近全图 [0,119,1000,859]。</li>
<li><b>模型理解：</b>把 c1 误当强支持（0.708/0.396）；把 PIM-only 异地 c4 当独立强支持，与 c1 拼成“TruFor 和 PIM 共同支持”，违反 rule 14“PIM-only 无可靠性未解释热点→Uncertain”与“只有自有热区实际相交才能写同区共同增强”；称“手臂和背景无具体结构能解释”，却没把前景前臂轮廓与 PIM 红斑对应；收到 fabricated_value 与同区引用核对两条反馈后 call6 原样重复。</li>
<li><b>控制器/规则：</b>A call4 final 反馈使模型正确写 Uncertain；C call4 允许补测；<code>_candidate_is_strong</code> 把 PIM-only≥0.90 计强候选（与 prompt 矛盾），使 CWf audit 认为 strong_candidate_count=1/adopted、无本地强档降级复核；<code>evidence_check</code> 正确报 fabricated_value + same_region_citation 但 failed 不阻断最终标签。</li>
<li><b>结论：</b>存在<b>跨区误用、单专家当双专家、忽略无可靠性</b>与确认偏误；PIM 证据本身异地（请求 c1 零响应），但被模型挪作支持；PIM-only 强档规则与 prompt 冲突放行。相对 A 的新 FP 由补测权限路径直接触发。</li>
</ul>"""
    if name == '44747':
        return """<ul>
<li><b>专家定位：</b>TruFor c1 强档 0.903/0.814，bbox 命中红熊猫整体；离线 truth mask 验证为真实编辑（Original 北极熊→Edited 红熊猫，bbox IoU 0.805、mask rect 像素 IoU 0.607、TruFor 高响应 mask IoU 0.716，可靠性≥0.6 后 IoU 0.662）。专家并未误报/漏定位。</li>
<li><b>模型看到/识别：</b>call3 images_attached=4；模型明确写出“响应强（0.903）且可靠性高（0.814）”，看到异常图红斑覆盖红熊猫轮廓。</li>
<li><b>为何未采纳：</b>以“红熊猫自然形态/毛发纹理或光照造成自然高响应/无可见编辑痕迹”推翻；同时又写“无具体结构能解释热区，因此应排除…判 Not tampered”，与 prompt“不能采纳也不能排除→Uncertain；看起来自然不足以否决；排除需具体匹配结构”直接矛盾；未考虑整对象替换/重绘及与周边岩石/水池来源关系。</li>
<li><b>PIM/机制：</b>未调用（收结时 PIM 可调用）；模型称“PIM 热图需按同区内容判断，不能以无图级分数为由跳过”，仍直接 Not tampered，未解释跳过理由；无 candidate_exclusion 复核（<code>_candidate_explained</code> 被“自然/纹理/光照”等宽词命中，<code>_candidate_policy_gap</code> strong 要求 TruFor/PIM overlap 故未触发）。</li>
<li><b>投递：</b>模型可见裁剪内容仅 71×75 px（280×171 画布，无框叠加），细节低分辨率，属次因（模型已读出正确数值）。</li>
<li><b>最优解决：</b>SFT 主修强候选语义+整对象替换+逻辑一致性；工程补 candidate_exclusion 对强 TruFor-only 候选拒绝的复核与裁剪放大；不需要改 TruFor 专家。</li>
</ul>"""
    if name == '41587':
        return """<ul>
<li><b>专家定位：</b>TruFor c1 强档 0.877/0.777，bbox 贴左下覆盖黄色出租车；离线 truth mask 验证为真实编辑（Original 白/银色轿车→Edited 黄色出租车，bbox IoU 0.660、mask rect 像素 IoU 0.616、TruFor 高响应 mask IoU 0.687，可靠性≥0.6 后 IoU 0.606）。专家命中真值。</li>
<li><b>模型看到/识别：</b>call3 images_attached=4；模型明确写出“强异常响应（0.877）和高可靠性（0.777）”。</li>
<li><b>为何未采纳：</b>以“黄色出租车车头、自然场景、无可见水印 logo 文字、自然图像内容”推翻并称“无法被具体结构解释，应被排除”；“无法解释却排除”自相矛盾，违反强候选规则；未考虑整辆车替换/重绘及与周边车流透视阴影关系；同时让低 PROBE 0.0027 压过强局部证据。</li>
<li><b>PIM/机制：</b>未调用（收结时 PIM 可调用）；TruFor 前称无需局部工具，被 coverage 复核强制 TruFor 后直接 Not tampered，未说明为何跳过 PIM；无 candidate_exclusion 复核；审计 heuristic 因否定句“无任何可见水印/logo/文字”误报 specific_rule_hit=true（不改变行为，但会误导离线筛选）。</li>
<li><b>投递：</b>模型可见裁剪内容约 70×92 px（297×170 画布，无框叠加），低分辨率缩略图；次因。</li>
<li><b>最优解决：</b>同 44747：SFT 主修；工程修 candidate_exclusion 强单专家触发、否定词启发式与裁剪放大；无需重训 TruFor。</li>
</ul>"""
    return ''

def render_pim17():
    s = PIM['summary']
    classes = ['纠正错误', '补充有效证据', '增强原有判断', '未提供有效增量', '引入误导证据']
    def dist_table():
        rows = []
        for label, key in [('全部 17', 'distribution_all'), ('原有 9', 'distribution_original9'), ('新增 8', 'distribution_new8')]:
            d = s[key]
            rows.append('<tr><td>' + label + '</td>' + ''.join(f'<td>{d[c]}</td>' for c in classes) + f'<td>{sum(d.values())}</td></tr>')
        return ('<table class="compact"><thead><tr><th>范围</th>' + ''.join(f'<th>{E(c)}</th>' for c in classes) + '<th>合计</th></tr></thead><tbody>' + '\n'.join(rows) + '</tbody></table>')
    head = ['范围','样本','真值（整图/局部）','TruFor 主候选与强度','PIM前局部','PIM 请求 / 实际响应区域','两专家同区?','PIM后局部','§14.130 最终','§14.136 最终','PIM 实际贡献']
    trs = []
    for r in PIM['rows']:
        pim_region = (f"请求 {r['pim_req_bbox']}；实际 {r['pim_actual_bbox']}（peak {r['pim_peak']}，高面积 {r['pim_high_frac']}）；{r['pim_candidates']}")
        trs.append(f"""<tr data-set="{E(r['set'])}"><td>{E(r['set'])}</td>
<td><b>{E(r['sample'])}</b><br><small>{E(r['sample_id'])}</small></td>
<td>{E(r['truth_label'])} / {E(r['truth_local'])}</td>
<td>{E(r['trufor_main'])}</td>
<td>{E(r['pre_pim_local'])}</td>
<td><b>原因：</b>{E(r['pim_reason'])}<br><b>区域：</b>{E(pim_region)}</td>
<td>{E(r['same_region'])}</td>
<td>{E(r['post_pim_local'])}</td>
<td>{E(r['A_final'])}</td>
<td>{E(r['C_final'])}</td>
<td>{contrib_badge(r['contribution_class'])}<br><small>{E(r['contribution_note'])}</small></td></tr>""")
    filt = """<div class="filters"><button onclick="filterRows('all')">全部 17</button>
<button onclick="filterRows('新增8')">新增 8（仅 C 调用）</button>
<button onclick="filterRows('原有9')">原有 9（A/C 均调用）</button></div>"""
    return f"""<section id="pim17"><h2>三、17 次 PIM 调用实际贡献（完整表）</h2>
<p>完整 CSV/JSON/Markdown 同目录：<a href="pim_17_contributions.md">pim_17_contributions.md</a> · <a href="pim_17_contributions.csv">pim_17_contributions.csv</a> · <a href="pim_17_contributions.json">pim_17_contributions.json</a>。分类按模型可见信息+离线核对综合；即使最终标签未变，也分析 PIM 是否带来有价值新证据（如 045 edited 命中真值但未达/未采纳仍记“补充有效证据”）。</p>
<h3>分布</h3>{dist_table()}
<p class="note">关键事实：6 个带请求框的 PIM 调用中，5 个请求框内 PIM 高响应为 0（51724、67476、016 original、026 original、Firefly；仅 081 命中请求框 80.4%）；17 次中 0 次纠正错误、4 次引入误导、3 次补充有效证据（045e 未被采纳）。</p>
{filt}
<div class="tablewrap"><table class="pimtable"><thead><tr>{''.join('<th>'+E(h)+'</th>' for h in head)}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>
</section>"""

def render_rule_audit():
    return """<section id="rules"><h2>四、规则与代码影响（已确认 vs 推测）</h2>
<h3>已确认（代码/prompt/案例）</h3>
<ol>
<li><b>同区互相印证条件与单专家强响应不统一：</b><code>mllm/message_builder.py:556</code> rule 14 明示“An unexplained hotspot with low reliability (or PIM-only, no reliability) supports local Uncertain”；<code>state_machine/candidate_policy.py</code> 直接 Tampered 要求 TruFor 强异常+高可靠性且 PIM 在该处重叠；deep 证据提示允许一位 TruFor 强专家支持 Tampered。但 <code>state_machine/controller.py:383 _candidate_is_strong</code> 把 <b>PIM-only mean≥0.90</b> 计为强候选，LAST CHECK 写“PIM-only 需响应≥0.90，或有同区强 TruFor 支持”。案例 Firefly C：PIM c4 0.925 PIM-only 异地在手臂 → 被计强候选（strong_candidate_count=1），无降级复核，最终 Tampered（真值 Not tampered）；Glide PIM-only 0.838 也被模型当 Tampered 依据。</li>
<li><b>“无自然解释”≠“足以判 Tampered”缺校验：</b>规则把“无具体同区反证”与强候选结合，但未强制先核对强档；0879/Columbia04/024e/081e 等把“无法解释”直接当 Tampered（候选未达强档）；44747/41587 反向写“无具体结构能解释”却 Not tampered，逻辑自相矛盾，evidence/synthesis check 均不查语义矛盾。</li>
<li><b>补测=确认旧判倾向（A/C 直接对照）：</b>0879/Firefly 在 TruFor 后 A/C 相同地误判 Fake/Tampered；A rewrite-only 反馈使其正确降级 Uncertain；C 允许 PIM 补测（请求/异地/低响）后 2/2 维持 Tampered。补测后 <code>local_closing_check_sent</code> 一次性不重检（<code>controller.py:1978,3311</code>），0879 C 的 strong_candidate_count=0 仍被接受。</li>
<li><b>evidence_check 失败仍接受标签：</b><code>controller.py:3849-3905</code> 只纠正一次；Firefly C 模型 call6 原样重复后 status=failed / correction_incomplete=evidence_reference_failed 仍接受 Fake/Tampered。且 fabricated_value 把 prompt 正常档位 [0.6,0.8) 误报，而 0879 的 “&gt;0.3” 因 0.3 串出现在“0.3%”漏报。</li>
<li><b>candidate_exclusion 不覆盖强 TruFor-only 拒绝：</b><code>_EXCLUSION_BASIS</code>（<code>controller.py:696</code>）把 纹理/边缘/阴影/光照/背景 等当排除依据；<code>_candidate_policy_gap</code>（<code>:801</code>）强证据要求 TruFor/PIM overlap；44747/41587 TruFor 单专家强档被 Not tampered 拒绝时 candidate_exclusion 未触发（related_review_rounds=[]）。<code>_candidate_has_specific_exclusion</code> 否定窗口漏“无任何可见”，41587 审计 specific_rule_hit=true 假阳性。</li>
<li><b>同区合并只用连通域全局 IoU≥0.20：</b><code>state_machine/candidate_regions.py:24,327</code>；小 TruFor 连通域被大 PIM 连通域包含时未合并：Imagen4 PIM 高响应覆盖 TruFor c2 90.7%/c3 99.1% 未合并；045 PIM c4 与 c1 交集占 TruFor c1 高响应 23.2%（框内部分重叠）未合并；模型据提示称“无同区交叠”。</li>
<li><b>PIM 请求框内实际响应未摘要投递：</b><code>experts/pim.py:231 region_summary</code> 与 <code>controller.py:2683-2747</code> aligned_pim 本可输出请求框内统计、PIM 实际 bbox、PIM 实际区上的 TruFor 交叉统计，但 C 未启用 <code>FORENSIC_EVIDENCE_PRESENTATION=aligned_pim</code>；证据提示只给 PIM 自有 c4（Firefly 未显示请求 c1 内 PIM=0）。</li>
<li><b>deep 裁剪投递：</b><code>controller.py:2625</code> <code>region_arg=None</code> 忽略模型 bbox；44747/41587 内容仅 71×75/70×92 px 嵌在 280×171/297×170 画布，0879 为近整栋建筑 1964×1648，Firefly 近全图；无候选框叠加，模型文本对 0879 c1 位置描述错误（称右侧穹顶下方，实际中央门扇）。</li>
<li><b>最终标签 gate 仅查 Tampered→overall Fake：</b><code>controller.py:4040+</code>，不核查强候选门槛、不核查强候选被自然词拒绝，0879（Tampered without strong）与 44747/41587（Fake/Not tampered with strong）都通过。</li>
</ol>
<h3>推测/待验证（不当作已证实）</h3>
<ul>
<li>4 焦点/17 PIM 小样本不能估计一般错误率；SFT 后是否稳定修正需留出 eval。</li>
<li>裁剪缩略图对 44747/41587 的具体贡献无法单轨迹分离；模型已读到正确数值，说明主因非没读到，但放大裁剪可能改善整对象替换感知，需后续 A/B。</li>
<li>PIM-only≥0.90 是 main 既有规则，应取消/仅在同区强 TruFor 支持时启用，还是保留并靠 SFT/审查，需工程+评测决策；本轮只确认与 prompt 冲突及 Firefly 案例影响。</li>
<li>fabricated_value 字符串匹配的 precision/recall 未系统测量，建议补单测中文阈值/否定句。</li>
</ul>
</section>"""

def render_six_answers():
    return """<section id="answers"><h2>五、审核结论：六个问题的直接回答</h2>
<ol class="answers">
<li><b>两个新增局部误报是否由本轮权限修复代码缺陷造成？</b><br>
<b>不是权限分类/调用执行实现错误，但属于本轮放开补测权限直接触发的控制流回归。</b> 两例 A/C 前 4 次模型输出逐字相同且初始均误判 Tampered；A 在 local_closing final/rewrite-only 反馈下正确降级 Uncertain；C normal 允许补测后，PIM 阴性/异地结果未能修正模型，且一次性 <code>local_closing</code> gate、PIM-only≥0.90 与 prompt 冲突、evidence_check 失败不阻断共同放行，导致相对 A 新增 2 FP。不能简单归为“纯模型误读”；若目标不回退，不应原样合 main。</li>
<li><b>为什么两张真 Tampered 图的强专家证据未采纳？</b><br>
44747e/41587e 两例 A/C 轨迹逐字相同（非本轮权限改动）。TruFor c1 强档且命中真值 mask（bbox IoU 0.805/0.660，矩形与 mask 像素 IoU 0.607/0.616，高响应 mask IoU 0.716/0.687；实际为北极熊→红熊猫整动物替换、白车→黄出租车整车辆替换）。模型读到并写出 0.903/0.814 与 0.877/0.777，却用“红熊猫自然形态/黄色出租车自然内容”推翻，同时称“无具体结构解释”，违反“自然外观不足以否决；不能采纳也不能排除→Uncertain；排除需具体匹配结构”，未考虑整对象替换。candidate_exclusion 因宽泛自然词与 lack of TruFor/PIM overlap 未触发；裁剪 71×75/70×92 px 过小无框叠加；PIM 未调用但可调用且无跳过理由。主因模型语义错误+控制器 gate 缺口，专家定位正确。</li>
<li><b>当前系统 PIM 实际有效增量？</b><br>
17 次：纠正错误 0；补充有效证据 3（016e、045e、081e，其中 045e 未采纳）；增强原有判断 2（e283、0808）；未提供有效增量 8；引入误导证据 4（Columbia04、026 original、Glide、Firefly）。新增 8：补充 2（045e、081e）、增强 1（0808）、未增 3（0879、016 original、024e）、误导 2（Firefly、Columbia04）、纠正 0。<b>零次纠正；净贡献偏负；6 个带请求框调用 5 个请求框内 PIM 高响应为 0，PIM 经常异地响应并被误用。</b></li>
<li><b>§14.136 是否适合直接合入 main？</b><br>
<b>不建议无条件直接合入。</b>权限修复工程目标（冲突 5→0、覆盖 60/60、局部 T 10/18、both 37、IoU 提升）有效，但相对 main §14.130 总体 53→52、真图 FP 2→3、局部 FP 4→6 的新回退直接涉及 0879/Firefly。建议先修补测后强档复检、PIM-only 规则对齐、evidence_check 失败阻断，并回归焦点4例+17 PIM+60图后再合；若仅研究分支保留且接受回退，需用户明确批准。</li>
<li><b>工程修复 vs 后续 SFT？</b><br>
工程：补测后强档复检/一次性 gate、PIM-only 强档与 prompt 统一、evidence_check 失败阻断与 fabricated/否定词修复、candidate_exclusion 覆盖强 TruFor-only 拒绝、PIM region_summary/aligned_pim 投递、同区 containment 判定、裁剪放大+框叠加+全图上下文。SFT：强候选语义/自然外观非反证/整对象替换/不得自相矛盾、阈值忠实不编造、PIM 跨区与请求框零响应处理、复核纠错服从、工具状态新鲜度、水印 vs 自然内容边界。工程先止血，SFT 解决模型语义稳定性。</li>
<li><b>具体 SFT 训练数据建议（含正/负配对轨迹）？</b><br>
优先构建完整多轮配对轨迹（原图+匿名证据图+证据 JSON+LAST CHECK/证据校验+逐轮 reasoning/verdict）：①47447e/41587e 强候选正例 vs Firefly 异地 PIM-only 与 016 original 水印负例；②081e c1/016e c2 同区 PIM 支持 vs 026 original 双专家同区误报 vs Firefly 跨区；③0879 A 正确阈值版（0.765/0.410→Uncertain） vs C 错误版（自创&gt;0.3→Tampered）+ 纠错后目标重写；④Glide PIM-only 0.838 误升 Tampered 负例 vs e283/0808/Seedream/67476/51724/Imagen4/0824 正确 Uncertain/Not tampered 阴性轨迹；⑤045e 真理命中但 0.731 未达强档的规则一致困难例。按机制分层划分 train/val/test，test 含 4 焦点+17 PIM+独立留出，评测同时看总体/局部指标与规则遵循率。</li>
</ol>
</section>"""

def main():
    cases_html = '\n'.join(render_focus(n, DATA['focus'][n]) for n in ['0879', 'firefly', '44747', '41587'])
    pim_html = render_pim17()
    rules_html = render_rule_audit()
    answers_html = render_six_answers()
    summary_cards = f"""
<div class="cards">
<div class="card"><div class="big">2</div><div>新增局部误报（§14.136 vs §14.130）<br>MNW 0879 / Firefly 20aff4</div></div>
<div class="card"><div class="big">2</div><div>强候选命中未采纳真编辑<br>AutoSplice 44747e / 41587e</div></div>
<div class="card"><div class="big">17</div><div>PIM 调用：原9 + 新8<br>0 纠正 / 3 有效补证 / 2 增强 / 8 无增量 / 4 误导</div></div>
<div class="card"><div class="big">0</div><div>本轮运行时代码/提示/阈值改动<br>纯离线分析与审核材料</div></div>
</div>"""
    toc = """<nav class="toc"><a href="#summary">总览</a><a href="#0879">0879 误报</a><a href="#firefly">Firefly 误报</a>
<a href="#44747">44747 强候选漏采纳</a><a href="#41587">41587 强候选漏采纳</a><a href="#pim17">17 次 PIM 贡献</a>
<a href="#rules">规则/代码影响</a><a href="#answers">六问回答</a></nav>"""
    html_doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>§14.137 局部证据采纳与 PIM 复核专项分析 · 审核页</title>
<style>
:root {{ --bg:#f6f7f9; --card:#fff; --ink:#17202a; --muted:#5b6770; --line:#dde2e8;
  --blue:#1f77ff; --green:#19b35c; --orange:#e07a00; --cyan:#009999; --magenta:#c800e0;
  --red:#c62828; --ok:#1b7f3b; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",Arial,sans-serif; }}
header {{ background:#111827; color:white; padding:22px 28px; }}
header h1 {{ margin:0 0 6px; font-size:22px; }}
header p {{ margin:4px 0; color:#d1d5db; }}
a {{ color:#1558d6; }}
.toc {{ display:flex; flex-wrap:wrap; gap:8px; padding:10px 28px; background:#fff; border-bottom:1px solid var(--line); position:sticky; top:0; z-index:10; }}
.toc a {{ text-decoration:none; padding:5px 10px; border:1px solid var(--line); border-radius:999px; color:#1f2937; background:#f9fafb; }}
.toc a:hover {{ background:#eef4ff; border-color:#b8d0ff; }}
main {{ max-width:1500px; margin:0 auto; padding:18px 24px 60px; }}
section {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px 22px; margin:18px 0; }}
h2 {{ margin-top:0; font-size:19px; border-bottom:2px solid #eef1f5; padding-bottom:8px; }}
h3 {{ font-size:16px; margin-top:22px; }}
h4 {{ font-size:14px; margin:16px 0 8px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin:12px 0; }}
.card {{ border:1px solid var(--line); border-radius:8px; padding:12px; background:#fbfcfe; }}
.card .big {{ font-size:30px; font-weight:700; color:#1558d6; line-height:1.1; }}
.verdictbar {{ display:flex; flex-wrap:wrap; gap:18px; align-items:center; background:#f8fafc; border:1px solid var(--line); padding:9px 12px; border-radius:8px; margin:8px 0 12px; }}
.chip {{ display:inline-block; padding:1px 8px; border-radius:999px; font-weight:600; font-size:12px; margin-left:4px; }}
.chip.fake {{ background:#e8f0fe; color:#174ea6; }} .chip.real {{ background:#e6f4ea; color:#137333; }}
.chip.uncertain {{ background:#fef7e0; color:#8a5a00; }} .chip.tampered {{ background:#fce8e6; color:#a50e0e; }}
.chip.nottampered {{ background:#e6f4ea; color:#137333; }}
.badge {{ display:inline-block; padding:1px 7px; border-radius:4px; font-size:12px; font-weight:600; background:#eef1f5; margin:1px 2px; }}
.badge.good {{ background:#d7f2df; color:#116329; }} .badge.ok {{ background:#e0efff; color:#1558d6; }}
.badge.none {{ background:#eceff1; color:#4b5563; }} .badge.bad {{ background:#ffd9d9; color:#a50e0e; }}
.badge.warn {{ background:#fff0c2; color:#7a4b00; }} .badge.fix {{ background:#dff3e4; color:#116329; }}
.note {{ color:var(--muted); font-size:13px; }}
.callout {{ border-left:4px solid #90a4ae; background:#f8fafc; padding:9px 12px; border-radius:4px; margin:10px 0; }}
.callout.warn {{ border-left-color:#e07a00; background:#fff8ec; }}
.callout.ok {{ border-left-color:#1b7f3b; background:#f0fbf3; }}
.callout ul {{ margin:6px 0 2px 18px; padding:0; }}
.gallery {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px; align-items:start; }}
.gallery.small {{ grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); }}
figure {{ margin:0; border:1px solid var(--line); border-radius:8px; background:#fff; padding:8px; }}
figure img {{ max-width:100%; height:auto; display:block; border-radius:4px; border:1px solid #eef1f5; }}
figcaption {{ font-size:12px; color:#374151; margin-top:6px; }}
table {{ border-collapse:collapse; width:100%; font-size:12.5px; }}
th, td {{ border:1px solid var(--line); padding:5px 7px; vertical-align:top; text-align:left; }}
th {{ background:#f3f5f8; font-weight:600; }}
table.compact td, table.compact th {{ font-size:12px; }}
.tablewrap {{ overflow-x:auto; }}
table.pimtable {{ min-width:1600px; }}
table.pimtable td {{ min-width:110px; }}
.msg {{ border:1px solid var(--line); border-radius:8px; margin:10px 0; padding:8px 10px; background:#fff; }}
.msg.gpt {{ border-left:4px solid #1f77ff; }}
.msg.user {{ border-left:4px solid #9e9e9e; }}
.msg.review {{ border-left:4px solid #e07a00; background:#fffaf0; }}
.msg.correction {{ border-left:4px solid #c62828; background:#fff5f5; }}
.msg.hint {{ border-left:4px solid #0f9d58; background:#f4fbf6; }}
.msg.state {{ border-left:4px solid #6b7280; }}
.msghead {{ font-weight:600; margin-bottom:5px; display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
.meta {{ font-weight:400; color:var(--muted); font-size:11.5px; }}
pre.raw {{ white-space:pre-wrap; word-break:break-word; background:#0f172a; color:#e5e7eb; padding:10px; border-radius:6px; font:12px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; max-height:520px; overflow:auto; margin:5px 0 0; }}
pre.raw.small {{ max-height:200px; }}
details.msg summary {{ cursor:pointer; font-weight:600; color:#374151; }}
.twocol {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
@media(max-width:900px) {{ .twocol {{ grid-template-columns:1fr; }} }}
.trajhead {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
.filters {{ margin:10px 0; display:flex; gap:8px; flex-wrap:wrap; }}
.filters button {{ border:1px solid var(--line); background:#f9fafb; padding:5px 10px; border-radius:6px; cursor:pointer; }}
.filters button:hover {{ background:#eef4ff; }}
ol.answers li {{ margin:9px 0; }}
code {{ background:#f1f5f9; padding:1px 4px; border-radius:3px; font-size:12px; }}
</style>
</head><body>
<header>
<h1>§14.137 局部证据采纳与 PIM 复核专项分析 · 审核页</h1>
<p>离线只读分析 · 分支 <code>codex/deep-review-preserve-coverage</code> · 数据：§14.130 A 与 §14.136 C 真实 traces、专家图与模型输出 · 真值 mask 仅离线判定位</p>
<p>配套：<a style="color:#93c5fd" href="report.md">完整分析报告 report.md</a> · <a style="color:#93c5fd" href="pim_17_contributions.md">17 次 PIM 贡献表</a> · <a style="color:#93c5fd" href="pim_17_contributions.csv">CSV</a> · <a style="color:#93c5fd" href="analysis_data_14137.json">数据 JSON</a></p>
</header>
{toc}
<main>
<section id="summary"><h2>总览与六个问题的直接回答</h2>
{summary_cards}
<div class="callout warn"><b>约束确认：</b>本轮只做离线分析与审核材料整理；未修改运行时代码、提示词、专家阈值或控制器规则；未补跑模型；未开展 SFT；未合并 main。HTML 与图片均为相对路径，可下载本目录直接本地打开。</div>
<ol class="answers">
<li><b>两新 FP 是否本轮权限修复代码缺陷？</b>不是权限判定本身实现错误，但属于放开补测权限直接触发的控制流回归：A 的 rewrite-only 反馈使模型正确降级 Uncertain；C 允许 PIM 补测后，一次性 local_closing gate 不重检、PIM-only≥0.90 与 prompt 规则冲突、evidence_check 失败不阻断，使两例保持/退回 Tampered。两个新 FP 均由补测路径直接产生，不应原样合 main。</li>
<li><b>两强候选为何未采纳？</b>44747e/41587e A/C 轨迹相同（非本轮改动）。TruFor c1 0.903/0.814 与 0.877/0.777 准确命中真值（离线：北极熊→红熊猫整动物替换、白车→黄出租车整车辆替换；bbox IoU .805/.660，mask 像素 IoU .607/.616，高响应 mask IoU .716/.687）。模型读到数值却用“自然形态/自然内容”推翻并写“无具体结构解释”却 Not tampered，违背强候选与逻辑规则；candidate_exclusion 未触发（宽泛自然词/缺 TruFor+PIM overlap），裁剪缩略图过小，PIM 可调用未调用且无跳过理由。主因模型语义+控制 gate，不是专家失败。</li>
<li><b>PIM 有效增量？</b>17 次：纠正 0 / 补充有效 3 / 增强 2 / 无增量 8 / 误导 4；新增8：0/2/1/3/2。0 次纠正错误；4 次支持错误结论或依据；6 个请求框 PIM 调用中 5 个框内零高响应；净增量偏负。</li>
<li><b>§14.136 适合直接合 main？</b>不建议无条件直接合。权限修复达成 5→0 冲突、覆盖 60/60、局部 T 10/18、both 37、IoU 提升，但总体 53→52、真图 FP 2→3、局部 FP 4→6 的新回退由两新 FP 造成且涉及上述未修 gate。建议先修再回归（焦点4例+17 PIM+60图）后合，或用户明确接受回退。</li>
<li><b>工程 vs SFT？</b>工程优先：补测后强档复检/取消一次性、PIM-only 规则与 prompt 统一、evidence_check 失败阻断/否定词修复、candidate_exclusion 覆盖强 TruFor-only 拒绝、PIM region_summary 投递、同区 containment、裁剪放大+框叠加。SFT：强候选语义/自然外观非反证/整对象替换、阈值忠实、跨区 PIM 与请求框零响应、复核纠错服从、工具状态新鲜度、水印 vs 自然内容。</li>
<li><b>SFT 数据建议？</b>制作完整多轮正负配对轨迹：①44747e/41587e 强候选正例 vs Firefly 异地 PIM-only/016 original 水印负例；②081e/016e 同区支持 vs 026 original 同区误报 vs Firefly 跨区；③0879 A 正确阈值版 vs C 自创&gt;0.3 错误版+纠错目标回复；④Glide PIM-only 0.838 误升 vs e283/0808/67476/51724/Seedream/Imagen4/0824 阴性正确；⑤045e 规则一致困难例；按机制分层划分 train/val/test。<a href="report.md">详见报告 §5.4</a></li>
</ol>
</section>
{cases_html}
{pim_html}
{rules_html}
{answers_html}
<footer style="color:#6b7280;font-size:12px;margin-top:20px">生成：离线脚本 scripts/build_analysis_14137.py + scripts/build_pim17_table_14137.py + scripts/render_analysis_14137.py · 全部图片相对路径 assets/ · 无外部依赖。</footer>
</main>
<script>
function filterRows(set) {{
  document.querySelectorAll('table.pimtable tbody tr').forEach(function(tr) {{
    tr.style.display = (set === 'all' || tr.dataset.set === set) ? '' : 'none';
  }});
}}
</script>
</body></html>"""
    (OUT / 'index.html').write_text(html_doc, encoding='utf-8')
    print('wrote', OUT / 'index.html', len(html_doc))

if __name__ == '__main__':
    main()
