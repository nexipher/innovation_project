#!/usr/bin/env python3
"""§14.200.3 Stage 1: apply the 20 delegated decisions, resolve additional
Columbia exact-source-tile duplicates, choose replacements (existing reserve
first; residual raw pool only where reserve same-content/same-dataset supply is
insufficient), choose independent reserve refills, and emit a validated plan.

No files in dataset/ are modified here.
"""
from __future__ import annotations
import collections, csv, json, sys
from datetime import datetime
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OLD = ROOT / 'dataset/benchmark2000_v1_candidate'
OLD_WORK = ROOT / 'sft_data/benchmark2000_selection_14200_2_20261226/work'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
ANA = EXP / 'analysis'
WORK.mkdir(parents=True, exist_ok=True)
ANA.mkdir(parents=True, exist_ok=True)
CONTENT_LABELS = {
    'person_face': '人物、人脸', 'document_text': '文档、票据、海报、场景文字',
    'nature_animals_plants': '风景、动物、植物',
    'architecture_city_transport': '建筑、城市、交通',
    'products_food_indoor': '商品、食物、室内物品',
    'activity_sports_news_complex': '活动、体育、新闻、复杂合成'}

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def load_pools():
    pools = {}
    for f in sorted((OLD_WORK / 'pools').glob('*.json')):
        for it in json.load(open(f, encoding='utf-8'))['items']:
            pools[(it['dataset'], it['truth_group'], it['source_id'])] = it
    return pools

def find_pool_item(pools, dataset, truth, source_id):
    key = (dataset, truth, source_id)
    if key not in pools:
        raise KeyError(f'pool item missing {key}')
    return pools[key]

def main():
    resolved = json.load(open(WORK / 'resolved2200_normalized_14200_3.json'))['rows']
    dec = json.load(open(WORK / 'resolved20_normalized_14200_3.json'))['decisions']
    ext = json.load(open(OLD_WORK / 'extracted_records.json'))
    cand_rows = list(csv.DictReader(open(OLD / 'manifests/candidate_manifest.csv', encoding='utf-8-sig')))
    res_rows = list(csv.DictReader(open(OLD / 'manifests/reserve_manifest.csv', encoding='utf-8-sig')))
    man = {r['sample_id']: r for r in cand_rows + res_rows}
    # rich records by sample_id with batch/order merged
    rich = {}
    for role in ('formal', 'reserve'):
        for it in ext[role]:
            sid = it['sample_id']
            r = dict(it)
            mr = man[sid]
            for k in ('batch', 'order', 'reserve_order'):
                r[k] = mr.get(k)
            rich[sid] = r
    assert len(rich) == 2200
    formal_order = [r['sample_id'] for r in cand_rows]
    reserve_order_sids = [r['sample_id'] for r in res_rows]
    assert len(formal_order) == 2000 and len(reserve_order_sids) == 200
    # resolved2200 index is the local workbench zero-based sequence (not the
    # batch/order manifest sequence). Verify it is a permutation 0..1999 /
    # 2000..2199 of the corresponding roles.
    formal_idx = sorted(int(resolved[s]['index']) for s in formal_order)
    reserve_idx = sorted(int(resolved[s]['index']) for s in reserve_order_sids)
    assert formal_idx == list(range(2000)), (formal_idx[:3], formal_idx[-3:])
    assert reserve_idx == list(range(2000, 2200)), (reserve_idx[:3], reserve_idx[-3:])
    # ---- decisions exact sets ----
    decision_replace = sorted([sid for sid, d in dec.items() if d['action'] == 'replace'],
                              key=lambda s: formal_order.index(s))
    decision_keep_local = [sid for sid, d in dec.items() if d['action'] == 'keep_separate_localization']
    decision_retire = [sid for sid, d in dec.items() if d['action'] == 'retire_reserve']
    assert len(decision_replace) == 16 and len(decision_keep_local) == 3 and len(decision_retire) == 1
    # ---- additional Columbia exact auth-tile duplicate handling (strict) ----
    # Rationale: component-level source map shows remaining exact same-auth-tile
    # conflicts not in the 20 decisions. Keep one item per connected conflict
    # component according to decision-preferred items where possible, otherwise
    # earliest formal index / reserve retention; drop remaining conflict members.
    # Chosen independent set was verified globally: all auth tile keys unique.
    extra_formal_remove = [
        # tile groups left by delegated decisions (1978/1982 decided preferred #1982;
        # 1979/1980/1991/2197 share canong3_02_sub_09)
        '8db978186f273ab7ef8a',  # #1978 bg canong3_02_sub_07 (keep #1982 preferred)
        '5cc74ae88a9a8ad9da01',  # #1980 bg canong3_02_sub_09 (keep #1979 earliest)
        '0ece463c638b434f33b4',  # #1991 bg canong3_02_sub_09
        # shared camera2 donor kodakdcs330_02_sub_01 (keep #1973 preferred)
        '5ffab74657fcb1a7c683',  # #1976
        'e10ae70bf56eda8b2628',  # #1977
        '89ef2c0417eed1a95bee',  # #1988 (also preferred by #1959; overridden by donor conflict with #1973)
        # shared camera2 donor kodakdcs330_03_sub_01 (keep #1981 preferred)
        '2f705026e8937a7b0b57',  # #1987
        'e73043a6c9f89878dacb',  # #1992
        '139d1f12d6697b124786',  # #1994
        '1a788d82643368ac0355',  # #1995 (also preferred by #1960; overridden by canonxt_14_sub_04/kodak_03 conflicts)
        # shared donor canonxt_05_sub_04 (keep #1974 preferred)
        '2d97f2ded913c60c8b8f',  # #1990 (also preferred by #1963; overridden by donor conflict with #1974)
        # shared donor kodakdcs330_01_sub_01 (keep #1985 preferred)
        '78e0aa708f806c99174f',  # #1999
        # R #1964 source canonxt_08_sub_04 equals camera2 donor of T #1996 (keep T #1996)
        [s for s in rich if s.startswith('7ff080db')][0],
    ]
    assert len(extra_formal_remove) == 13 and len(set(extra_formal_remove)) == 13
    for sid in extra_formal_remove:
        assert sid in formal_order and sid not in decision_replace
    extra_reserve_retire = [
        'b4cb930a9209f75cb1f8',  # reserve R canonxt_08_sub_05 = patch donor of formal T #1972
        '47e1f7739da7abae1369',  # reserve T bg canong3_02_sub_09 duplicate group
        '1ef745da8f0b88604474',  # reserve T donor kodakdcs330_03_sub_01 duplicate group
    ]
    for sid in extra_reserve_retire:
        assert sid in reserve_order_sids and sid not in decision_retire
    # Columbia map validation for all kept Columbia
    smap = json.load(open(WORK / 'columbia_splc_source_map_full_14200_3.json'))['splc_map']
    def columbia_keys(rec):
        if rec['dataset'] != 'Columbia':
            return []
        if rec['truth_group'] == 'R':
            return [rec['source_id']]
        mp = smap.get(rec['source_id'])
        assert mp, rec['source_id']
        bg = mp['cam1_background']['source_stem']
        cam2 = (mp['cam2_patch'].get('best_cam2') or {}).get('source_stem')
        assert bg and cam2, rec['source_id']
        return [bg, cam2]
    # ---- explicit raw placements (chosen after visual pre-review) ----
    # Each: (pool dataset, truth, source_id, visual_class, visual_note)
    raw_formal_specs = {
        ('M2_local_600', 'R', 'document_text'): [
            ('Columbia', 'R', 'canonxt_11_sub_06', 'document_text', '公告栏/多张海报文字'),
            ('Columbia', 'R', 'canonxt_29_sub_05', 'document_text', '公告栏与张贴通知文字'),
            ('Columbia', 'R', 'nikond70_02_sub_06', 'document_text', '印刷公式/表格纸页'),
            ('Columbia', 'R', 'canonxt_17_sub_04', 'document_text', '书架与书脊文字'),
        ],
        ('M2_local_600', 'T', 'products_food_indoor'): [
            ('CoCoGlide', 'T', '562059', 'products_food_indoor', '碗装谷物/苹果食物静物'),
            ('CoCoGlide', 'T', '348708', 'products_food_indoor', '碗装谷物与香蕉切片食物'),
            ('CoCoGlide', 'T', '104612', 'products_food_indoor', '面食/蔬菜餐盘'),
        ],
    }
    raw_reserve_specs = {
        ('M2_local_600', 'R'): [
            # 4 products, 2 documents, 1 architecture, 1 nature
            ('CoCoGlide', 'R', '312406', 'products_food_indoor', '桌面香蕉静物'),
            ('CoCoGlide', 'R', '209142', 'products_food_indoor', '碗装西兰花餐食'),
            ('CoCoGlide', 'R', '2149', 'products_food_indoor', '青苹果静物'),
            ('CoCoGlide', 'R', '216636', 'products_food_indoor', '巧克力蛋糕甜点'),
            ('Columbia', 'R', 'nikond70_02_sub_08', 'document_text', '日历/日程表格页'),
            ('Columbia', 'R', 'canonxt_17_sub_09', 'document_text', '书架与书脊文字'),
            ('CASIA', 'R', 'Au_arc_0001', 'architecture_city_transport', '教堂/广场建筑'),
            ('CASIA', 'R', 'Au_ani_0001', 'nature_animals_plants', '草地斑马动物'),
        ],
        ('M2_local_600', 'T'): [
            # 9 products, 3 architecture, 3 nature
            ('CoCoGlide', 'T', '161820', 'products_food_indoor', '香蕉静物'),
            ('CoCoGlide', 'T', '548506', 'products_food_indoor', '梨/苹果水果静物'),
            ('CoCoGlide', 'T', '581781', 'products_food_indoor', '摊位香蕉陈列'),
            ('CoCoGlide', 'T', '375078', 'products_food_indoor', '金属勺子桌面静物'),
            ('CoCoGlide', 'T', '255912', 'products_food_indoor', '三明治食物'),
            ('CoCoGlide', 'T', '350388', 'products_food_indoor', '蔬菜浓汤餐食'),
            ('CoCoGlide', 'T', '356498', 'products_food_indoor', '烤制面食/蔬菜'),
            ('CoCoGlide', 'T', '389381', 'products_food_indoor', '便当餐盒食物'),
            ('CoCoGlide', 'T', '549167', 'products_food_indoor', '米饭蔬菜餐盘'),
            ('CASIA', 'T', 'Sp_S_NND_A_sec0005_sec0005_0264', 'architecture_city_transport', '城市街道/公交车建筑场景'),
            ('CASIA', 'T', 'Sp_S_NNN_A_arc0020_arc0020_0014', 'architecture_city_transport', '广场/纪念碑建筑'),
            ('CASIA', 'T', 'Sp_S_NNN_A_arc0053_arc0053_0019', 'architecture_city_transport', '多层塔式建筑'),
            ('CASIA', 'T', 'Sp_S_CND_A_pla0016_pla0016_0196', 'nature_animals_plants', '粉色花丛植物'),
            ('CASIA', 'T', 'Sp_S_CRN_A_pla0023_pla0023_0229', 'nature_animals_plants', '黄色花丛植物'),
            ('CASIA', 'T', 'Sp_S_NNN_A_ani0031_ani0031_0197', 'nature_animals_plants', '野外猴群动物'),
        ],
        ('M3_cross_1000', 'T'): [
            ('DocTamper', 'T', 'SCD_000016841', 'document_text', '中文/数字票据文字编辑（15.00）'),
            ('DocTamper', 'T', 'FCD_000000007', 'document_text', '英文印刷文档段落编辑'),
            ('DocTamper', 'T', 'FCD_000000010', 'document_text', '英文印刷文档段落编辑'),
        ],
    }
    pools = load_pools()
    # existing active reserve selection
    consumed_reserve = {
        # final formal replacement candidates from existing reserve
        ('M3_cross_1000', 'T', 'document_text'): [
            '6e5513db583fa119d8d6',  # AIForge reserve T xfund_01154
            '3496dc83eb0d1a6dd625',  # DocTamper reserve T Testing_000024693
            '4a929431cc3565c39acc',  # DocTamper reserve T SCD_000004348
        ],
        ('M2_local_600', 'R', 'products_food_indoor'): [
            '25ee3bc08cd71a9ef9b6',  # CoCoGlide 36844
            'a3c2ff3bcdd990f76a1b',  # CoCoGlide 43581
            '1ca983c4187f49033eba',  # COVERAGE 1
            '33ac7345ecd5cb67a4fb',  # COVERAGE 38
        ],
        ('M2_local_600', 'R', 'architecture_city_transport'): [
            '3c8346fa0e450e7b6df4',  # CASIA Au_arc_0013
        ],
        ('M2_local_600', 'R', 'nature_animals_plants'): [
            'c131d55c15c7bc4e3782',  # IMD2020 1af2jv
        ],
        ('M2_local_600', 'T', 'products_food_indoor'): [
            'fdb754997ce7589e9739',  # COVERAGE 39
            '9f7be2c1d0730d04e167',  # CoCoGlide 210030
            'e977bf6010ebc875b47e',  # COVERAGE 81
            'e69581708916d18f16b7',  # COVERAGE 27
            '780bcd139a0ab4d91065',  # CoCoGlide 160666
            'e3cc3b1d90de0bbc2edd',  # COVERAGE 35
            '3ae5eba2c0a93ee2ef0d',  # Columbia canong3_canonxt_sub_26
        ],
        ('M2_local_600', 'T', 'document_text'): [
            '27a038dfb8f1351c45d9',  # CoCoGlide 222299
            '0b8d67c844531ded8e7e',  # IMD2020 1b6yyc/c94bbxr_0
        ],
        ('M2_local_600', 'T', 'architecture_city_transport'): [
            'ead64359d00920b4278c',  # Korus DSC06349
            '1038a375deb8faaf476a',  # Korus DPP0405
            '8066b3f621237ef01eb1',  # CASIA Sp_S_NNN_A_sec0013_sec0013_0036
        ],
        ('M2_local_600', 'T', 'nature_animals_plants'): [
            '73859a65b4daca846a7d',  # CASIA Sp_S_NND_A_nat0044_nat0044_0261
        ],
    }
    # validate reserve lists against active / decisions / content / module
    retired_all = set(decision_retire) | set(extra_reserve_retire)
    consumed_all = [sid for arr in consumed_reserve.values() for sid in arr]
    assert len(consumed_all) == len(set(consumed_all)) == 22
    for sid in consumed_all:
        assert sid in reserve_order_sids and sid not in retired_all
        r = rich[sid]
        assert r['role'] == 'reserve'
    for key, arr in consumed_reserve.items():
        mod, truth, cc = key
        for sid in arr:
            r = rich[sid]
            assert (r['module'], r['truth_group']) == (mod, truth)
            assert resolved[sid]['content_class'] == cc, (sid, resolved[sid]['content_class'], cc)
    # build formal replacement pool by key
    repl_by_key = {}
    for key, arr in consumed_reserve.items():
        repl_by_key[key] = [
            {'kind': 'reserve_promote', 'sample_id': sid, 'candidate_id': rich[sid]['candidate_id'],
             'dataset': rich[sid]['dataset'], 'source_id': rich[sid]['source_id'],
             'content_class': resolved[sid]['content_class'],
             'visual_note': '沿用 resolved2200 本地视觉预审分类',
             'reserve_order': rich[sid]['reserve_order']}
            for sid in arr]
    for key, specs in raw_formal_specs.items():
        items = []
        for (ds, truth, src, vc, note) in specs:
            it = find_pool_item(pools, ds, truth, src)
            items.append({'kind': 'raw_pool', 'candidate_id': it['candidate_id'],
                          'dataset': ds, 'truth_group': truth, 'source_id': src,
                          'content_class': vc, 'visual_note': note,
                          'pool_key': f'{ds}:{truth}:{src}'})
        repl_by_key.setdefault(key, []).extend(items)
    # check counts vs removed formal slots
    removed_slots = []
    for sid in formal_order:
        if sid in decision_replace:
            reason_kind = 'delegated_review_replace'
        elif sid in extra_formal_remove:
            reason_kind = 'extra_columbia_source_tile_dedup'
        else:
            continue
        r = rich[sid]
        removed_slots.append({
            'sample_id': sid, 'old_index': formal_order.index(sid),
            'batch': int(r['batch']), 'order': int(r['order']),
            'module': r['module'], 'truth_group': r['truth_group'],
            'content_class': resolved[sid]['content_class'],
            'dataset': r['dataset'], 'source_id': r['source_id'],
            'candidate_id': r['candidate_id'],
            'reason_kind': reason_kind,
            'decision': dec.get(sid),
            'old_auto_content_class': r['content_class'],
            'old_auto_content_source': r.get('content_source'),
        })
    assert len(removed_slots) == 29
    need = collections.Counter((s['module'], s['truth_group'], s['content_class']) for s in removed_slots)
    have = collections.Counter()
    for key, arr in repl_by_key.items():
        have[key] = len(arr)
    assert need == have, (need, have)
    # assign replacements per slot in formal order: prefer same dataset first,
    # then existing reserve before raw-pool candidates (deterministic list order).
    assigned_repl = []
    used_cids = set()
    for slot in removed_slots:
        key = (slot['module'], slot['truth_group'], slot['content_class'])
        avail = [x for x in repl_by_key[key] if x['candidate_id'] not in used_cids]
        if not avail:
            raise RuntimeError(f'no replacement left for {key} slot {slot["sample_id"]}')
        def prio(x):
            return (0 if x['dataset'] == slot['dataset'] else 1,
                    0 if x['kind'] == 'reserve_promote' else 1)
        rep = dict(min(avail, key=prio))
        used_cids.add(rep['candidate_id'])
        rep['slot'] = slot
        assigned_repl.append(rep)
    # reserve vacant slots and refill raw assignment
    vacant_reserve = []
    for sid in reserve_order_sids:
        if sid in retired_all:
            vacant_reserve.append(('retired', sid))
        elif sid in consumed_all:
            vacant_reserve.append(('promoted_to_formal', sid))
    assert len(vacant_reserve) == 26
    raw_refill_list = []
    for key, specs in raw_reserve_specs.items():
        mod, truth = key
        for (ds, tr, src, vc, note) in specs:
            assert tr == truth
            it = find_pool_item(pools, ds, tr, src)
            raw_refill_list.append({
                'kind': 'raw_pool_reserve_refill', 'candidate_id': it['candidate_id'],
                'dataset': ds, 'truth_group': tr, 'source_id': src,
                'module': mod, 'content_class': vc, 'visual_note': note,
                'pool_key': f'{ds}:{tr}:{src}',
            })
    # assign refill items to vacated reserve order slots with same module/truth,
    # sorted by reserve_order; inheritance of slot plan metadata
    vac_by_key = collections.defaultdict(list)
    for why, sid in vacant_reserve:
        r = rich[sid]
        vac_by_key[(r['module'], r['truth_group'])].append({
            'why': why, 'old_sample_id': sid,
            'reserve_order': int(r['reserve_order']),
            'old_candidate_id': r['candidate_id'],
            'old_dataset': r['dataset'],
            'old_source_id': r['source_id'],
            'module': r['module'], 'truth_group': r['truth_group'],
            'quota_row': r['quota_row'], 'subquota': r['subquota'],
            'planned_dataset': r['planned_dataset'],
            'planned_truth': r['planned_truth'],
            'selection_slot': r.get('selection_slot'),
            'slot_pick_order': r.get('slot_pick_order'),
            'original_quota_dataset': r.get('original_quota_dataset'),
            'substitution': r.get('substitution', False),
            'substitution_note': r.get('substitution_note', ''),
        })
    for k in vac_by_key:
        vac_by_key[k].sort(key=lambda x: x['reserve_order'])
    refill_by_key = collections.defaultdict(list)
    for it in raw_refill_list:
        refill_by_key[(it['module'], it['truth_group'])].append(it)
    assert {k: len(v) for k, v in vac_by_key.items()} == {k: len(v) for k, v in refill_by_key.items()}, (
        {k: len(v) for k, v in vac_by_key.items()}, {k: len(v) for k, v in refill_by_key.items()})
    refill_assignments = []
    for k, vacs in vac_by_key.items():
        for vac, it in zip(vacs, refill_by_key[k]):
            it = dict(it)
            it['assigned_vacant_reserve_slot'] = vac
            refill_assignments.append(it)
    # Validate all groups globally for final set (existing kept + replacements + refills)
    # Build final identity set with key function (Columbia auth tiles)
    existing_kept_formal = [sid for sid in formal_order
                            if sid not in set(s['sample_id'] for s in removed_slots)]
    # consumed reserve are removed from reserve; retired removed; refill raw new; kept reserve rest
    kept_reserve = [sid for sid in reserve_order_sids
                    if sid not in retired_all and sid not in set(consumed_all)]
    # check Columbia auth keys unique among: kept formal existing, promoted reserve, raw columbia formal/reserve, kept reserve
    col_uses = collections.defaultdict(list)
    def add_col(sid_like, rec_like, tag):
        if rec_like.get('dataset') != 'Columbia':
            return
        if rec_like.get('truth_group') == 'R':
            ks = [rec_like['source_id']]
        else:
            mp = smap[rec_like['source_id']]
            ks = [mp['cam1_background']['source_stem'],
                  mp['cam2_patch']['best_cam2']['source_stem']]
        for k in ks:
            col_uses[k].append({'tag': tag, 'sample_id': sid_like,
                                'source_id': rec_like['source_id']})
    for sid in existing_kept_formal:
        r = rich[sid]
        add_col(sid, r, 'formal_kept')
    for sid in kept_reserve:
        r = rich[sid]
        add_col(sid, r, 'reserve_kept')
    for rep in assigned_repl:
        if rep['dataset'] == 'Columbia':
            if rep['kind'] == 'reserve_promote':
                add_col(rep['sample_id'], rich[rep['sample_id']], 'formal_promoted_reserve')
            else:
                add_col(rep['candidate_id'], {'dataset': 'Columbia', 'truth_group': rep['truth_group'],
                                               'source_id': rep['source_id']}, 'formal_raw')
    for it in refill_assignments:
        if it['dataset'] == 'Columbia':
            add_col(it['candidate_id'], {'dataset': 'Columbia', 'truth_group': it['truth_group'],
                                          'source_id': it['source_id']}, 'reserve_raw_refill')
    col_dups = {k: v for k, v in col_uses.items() if len(v) > 1}
    assert not col_dups, col_dups
    # Validate source/base/donor group uniqueness across final selected (all datasets),
    # using old + new keys; note Columbia base/donor will be set to auth tiles.
    # Build key sets for final items.
    final_key_uses = collections.defaultdict(set)
    def keys_for_final(rec, kind):
        out = []
        ds = rec.get('dataset')
        if ds == 'Columbia':
            if rec.get('truth_group') == 'R':
                out.append(('base', f"Columbia:auth:{rec['source_id']}"))
            else:
                mp = smap[rec['source_id']]
                out.append(('base', f"Columbia:auth:{mp['cam1_background']['source_stem']}"))
                out.append(('donor', f"Columbia:auth:{mp['cam2_patch']['best_cam2']['source_stem']}"))
            out.append(('source_key', rec.get('source_key') or f"Columbia:{rec['source_id']}"))
            return out
        # non-Columbia: legacy keys from rich/pool
        for k in ('source_key', 'base_group', 'donor_group'):
            if rec.get(k):
                out.append((k, rec[k]))
        if ds == 'CASIA' and rec.get('truth_group') == 'T' and rec.get('donor_group'):
            out.append(('donor', rec['donor_group']))
        # same value may appear in source_key/base_group for one item; de-dup per item
        seen = set(); ded = []
        for kt, g in out:
            if g not in seen:
                seen.add(g); ded.append((kt, g))
        return ded
    # existing kept non-columbia from rich; raw from pool
    for sid in existing_kept_formal:
        for kt, g in keys_for_final(rich[sid], 'formal'):
            final_key_uses[g].add(('formal', sid))
    for sid in kept_reserve:
        for kt, g in keys_for_final(rich[sid], 'reserve'):
            final_key_uses[g].add(('reserve', sid))
    for rep in assigned_repl:
        if rep['kind'] == 'reserve_promote':
            rec = rich[rep['sample_id']]
            for kt, g in keys_for_final(rec, 'formal'):
                final_key_uses[g].add(('formal', rep['sample_id']))
        else:
            it = pools[(rep['dataset'], rep['truth_group'], rep['source_id'])]
            for kt, g in keys_for_final(it, 'formal'):
                final_key_uses[g].add(('formal', rep['candidate_id']))
    for it in refill_assignments:
        p = pools[(it['dataset'], it['truth_group'], it['source_id'])]
        for kt, g in keys_for_final(p, 'reserve'):
            final_key_uses[g].add(('reserve', it['candidate_id']))
    # source groups uniqueness: report duplicates (source_key/base/donor keys).
    # Note: for non-Columbia donor_group may be shared? old selected guaranteed none.
    dup_keys = {k: v for k, v in final_key_uses.items() if len(v) > 1}
    # assert no cross-role or same-role duplicate group
    assert not dup_keys, list(dup_keys.items())[:20]
    # Save raw candidate records (full pool descriptors) for standardization
    raw_formal_records = []
    for rep in assigned_repl:
        if rep['kind'] == 'raw_pool':
            it = dict(find_pool_item(pools, rep['dataset'], rep['truth_group'], rep['source_id']))
            it['_planned_visual_class'] = rep['content_class']
            it['_visual_note'] = rep['visual_note']
            it['_slot'] = rep['slot']
            raw_formal_records.append(it)
    raw_reserve_records = []
    for it in refill_assignments:
        p = dict(find_pool_item(pools, it['dataset'], it['truth_group'], it['source_id']))
        p['_planned_visual_class'] = it['content_class']
        p['_visual_note'] = it['visual_note']
        p['_assigned_vacant_reserve_slot'] = it['assigned_vacant_reserve_slot']
        raw_reserve_records.append(p)
    assert len(raw_formal_records) == 7 and len(raw_reserve_records) == 26
    # decision application records
    decision_applied = {}
    preferred_removed = []
    removed_all_formal = set(s['sample_id'] for s in removed_slots)
    for sid, d in dec.items():
        rec = dict(d)
        if d['action'] == 'replace':
            rep = next(x for x in assigned_repl if x['slot']['sample_id'] == sid)
            rec['applied'] = True
            rec['replacement_kind'] = rep['kind']
            rec['replacement_candidate_id'] = rep['candidate_id']
            rec['replacement_dataset'] = rep['dataset']
            rec['replacement_source_id'] = rep['source_id']
            rec['replacement_sample_id'] = rep.get('sample_id')
            rec['replacement_visual_class'] = rep['content_class']
            if d.get('preferred_sample_id'):
                rec['preferred_survives_final'] = d['preferred_sample_id'] not in removed_all_formal and d['preferred_sample_id'] not in retired_all
                if not rec['preferred_survives_final']:
                    preferred_removed.append({
                        'decision_replaced_sample_id': sid,
                        'decision_preferred_sample_id': d['preferred_sample_id'],
                        'reason': 'preferred item itself removed by extra Columbia exact auth-tile dedup (camera2 donor/background reuse); see extra_columbia_dedup',
                        'extra_conflict_kept_sample_ids': [x for x in ['fac5c31972553488cd81', '03ac299f86c9e8657d91', '807c45ab0ec364e78b9e']]
                    })
        elif d['action'] == 'keep_separate_localization':
            rec['applied'] = True
            rec['still_in_formal'] = sid not in removed_all_formal
            rec['scope'] = 'keep_overall_and_local_classification; bbox/mask IoU excluded from primary localization metrics and reported as IMD2020 localization-ambiguity observation subset'
        elif d['action'] == 'retire_reserve':
            rec['applied'] = True
            rec['retired'] = True
        decision_applied[sid] = rec
    plan = {
        'schema': 'replacement_plan_14200_3/1', 'created_at': now(),
        'decision_replace_sids': decision_replace,
        'decision_keep_separate_localization_sids': decision_keep_local,
        'decision_retire_reserve_sids': decision_retire,
        'extra_formal_remove': extra_formal_remove,
        'extra_reserve_retire': extra_reserve_retire,
        'extra_removed_slots': [s for s in removed_slots if s['reason_kind'].startswith('extra')],
        'removed_formal_slots': removed_slots,
        'formal_replacements': assigned_repl,
        'consumed_reserve_sids': consumed_all,
        'retired_reserve_sids': sorted(retired_all),
        'reserve_refill_assignments': refill_assignments,
        'decision_application': decision_applied,
        'decision_preferred_overridden_by_extra_dedup': preferred_removed,
        'columbia_auth_tile_uses': {k: v for k, v in sorted(col_uses.items())},
        'group_isolation_check': {'duplicate_groups_n': len(dup_keys),
                                  'duplicate_groups_sample': {k: sorted(v) for k, v in list(dup_keys.items())[:20]},
                                  'passed': not dup_keys},
        'counts': {
            'formal_removed': len(removed_slots),
            'formal_replacements_reserve': sum(1 for x in assigned_repl if x['kind'] == 'reserve_promote'),
            'formal_replacements_raw': sum(1 for x in assigned_repl if x['kind'] == 'raw_pool'),
            'reserve_retired': len(retired_all),
            'reserve_consumed_promoted': len(consumed_all),
            'reserve_raw_refills': len(refill_assignments),
            'raw_formal_records': len(raw_formal_records),
            'raw_reserve_records': len(raw_reserve_records),
        },
        'visual_pre_review_source': 'local_visual_pre_review_14200_3',
    }
    (WORK / 'replacement_plan_14200_3.json').write_text(
        json.dumps(plan, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (WORK / 'new_raw_formal_items_14200_3.json').write_text(
        json.dumps(raw_formal_records, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (WORK / 'new_raw_reserve_items_14200_3.json').write_text(
        json.dumps(raw_reserve_records, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # lightweight CSV mapping
    rows = []
    for rep in assigned_repl:
        s = rep['slot']
        rows.append({
            'slot_old_sample_id': s['sample_id'], 'slot_old_index': s['old_index'],
            'batch': s['batch'], 'order': s['order'], 'module': s['module'],
            'truth_group': s['truth_group'], 'content_class': s['content_class'],
            'old_dataset': s['dataset'], 'old_source_id': s['source_id'],
            'removal_reason': s['reason_kind'],
            'replacement_kind': rep['kind'],
            'replacement_candidate_id': rep['candidate_id'],
            'replacement_sample_id': rep.get('sample_id', ''),
            'replacement_dataset': rep['dataset'],
            'replacement_source_id': rep['source_id'],
            'replacement_visual_class': rep['content_class'],
            'replacement_visual_note': rep['visual_note'],
        })
    import csv as _csv
    with open(WORK / 'replacement_mapping_planned_14200_3.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = _csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(json.dumps({'counts': plan['counts'],
                      'preferred_overridden': len(preferred_removed),
                      'group_isolation': plan['group_isolation_check'],
                      'columbia_uses': len(col_uses)}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
