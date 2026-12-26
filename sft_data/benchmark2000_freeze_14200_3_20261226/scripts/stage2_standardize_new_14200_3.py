#!/usr/bin/env python3
"""§14.200.3 Stage 2: extract and standardize the 33 new raw images (7 formal
replacements + 26 reserve refills) using the exact §14.200.2 protocol and
attach assistant visual pre-review labels + mask QA. Writes only to this EXP
work dir; frozen dataset is assembled later."""
from __future__ import annotations
import json, shutil, sys, traceback
from datetime import datetime
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OLD_SCRIPTS = ROOT / 'sft_data/benchmark2000_selection_14200_2_20261226/scripts'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
NEW_STD = WORK / 'new_std_14200_3'
NEW_REF = WORK / 'new_ref_std_14200_3'
sys.path.insert(0, str(OLD_SCRIPTS))
from stage3_standardize_14200_2 import process_item, _load_polygon_index, SAMPLE_ID_HEX
from common_14200_2 import CONTENT_LABELS

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def main():
    plan = json.load(open(WORK / 'replacement_plan_14200_3.json'))
    raw_formal = json.load(open(WORK / 'new_raw_formal_items_14200_3.json'))
    raw_reserve = json.load(open(WORK / 'new_raw_reserve_items_14200_3.json'))
    if NEW_STD.exists():
        shutil.rmtree(NEW_STD)
    if NEW_REF.exists():
        shutil.rmtree(NEW_REF)
    NEW_STD.mkdir(parents=True, exist_ok=True)
    NEW_REF.mkdir(parents=True, exist_ok=True)
    poly_idx = _load_polygon_index()
    # existing sample ids to guard collisions
    old_man = (json.load(open(ROOT / 'dataset/benchmark2000_v1_candidate/manifests/candidate_manifest.json')) +
               json.load(open(ROOT / 'dataset/benchmark2000_v1_candidate/manifests/reserve_manifest.json')))
    existing_ids = {x['sample_id'] for x in old_man}
    out = {'schema': 'new_standardized_records_14200_3/1', 'created_at': now(),
           'formal': [], 'reserve': [], 'errors': []}
    all_new = {}
    # map raw candidate id -> plan placement info
    formal_plan_by_cid = {}
    for rep in plan['formal_replacements']:
        if rep['kind'] == 'raw_pool':
            formal_plan_by_cid[rep['candidate_id']] = rep
    reserve_plan_by_cid = {}
    for it in plan['reserve_refill_assignments']:
        reserve_plan_by_cid[it['candidate_id']] = it
    for role, arr, pmap in (('formal', raw_formal, formal_plan_by_cid),
                            ('reserve', raw_reserve, reserve_plan_by_cid)):
        for i, it in enumerate(arr, 1):
            try:
                cid = it['candidate_id']
                if cid not in pmap:
                    raise RuntimeError(f'placement plan missing for {cid}')
                rec, final_sha = process_item(it, role, poly_idx, NEW_STD, NEW_REF)
                sid = rec['sample_id']
                if sid in existing_ids or sid in all_new:
                    raise RuntimeError(f'sample_id collision {sid} with existing/new')
                all_new[sid] = cid
                # original auto classification preserved
                rec['auto_content_class_original'] = it.get('content_class')
                rec['auto_content_label_original'] = CONTENT_LABELS.get(it.get('content_class'), it.get('content_class'))
                rec['auto_content_confidence_original'] = it.get('content_confidence')
                rec['auto_content_source_original'] = it.get('content_source')
                rec['auto_content_flags_original'] = it.get('content_flags', [])
                # local/assistant visual pre-review classification
                vclass = it['_planned_visual_class']
                rec['content_class'] = vclass
                rec['content_label'] = CONTENT_LABELS.get(vclass, vclass)
                rec['content_confidence'] = 1.0
                rec['content_source'] = 'assistant_visual_pre_review_14200_3'
                rec['content_flags'] = ['visual_pre_review_manual_14200_3']
                rec['visual_pre_review'] = {
                    'source': 'assistant_visual_pre_review_14200_3',
                    'method': 'contact_sheet_visual_inspection_by_assistant',
                    'image_viewed': True,
                    'mask_overlay_checked': role == 'formal' and it['truth_group'] == 'T' or role == 'reserve' and it['truth_group'] == 'T',
                    'note': it.get('_visual_note', ''),
                }
                rec['_placement'] = {'plan_kind': pmap[cid]['kind'],
                                     'candidate_id': cid}
                if role == 'formal':
                    rec['_slot'] = pmap[cid]['slot']
                    rec['_replacement_info'] = pmap[cid]
                else:
                    rec['_assigned_vacant_reserve_slot'] = pmap[cid]['assigned_vacant_reserve_slot']
                # mask sanity checks
                if it['truth_group'] == 'T':
                    mq = rec.get('mask_qa')
                    if not mq:
                        raise RuntimeError('T item has no mask_qa')
                    ar = mq.get('mask_area_ratio')
                    if ar is None or ar <= 0 or ar >= 0.95:
                        raise RuntimeError(f'invalid mask_area_ratio {ar}')
                out[role].append(rec)
                print(f'[{role}] {i}/{len(arr)} {cid} -> {sid} {rec["final_width"]}x{rec["final_height"]} '
                      f'class={vclass} mask_kind={rec["mask_kind"]} area={((rec.get("mask_qa") or {}).get("mask_area_ratio"))}', flush=True)
            except Exception as exc:
                err = {'role': role, 'candidate_id': it.get('candidate_id'),
                       'error': f'{type(exc).__name__}: {exc}', 'trace': traceback.format_exc()}
                out['errors'].append(err)
                print('[ERROR]', err['candidate_id'], err['error'], flush=True)
    # validate expected counts
    assert len(out['formal']) == 7 and len(out['reserve']) == 26, (len(out['formal']), len(out['reserve']), out['errors'])
    assert not out['errors']
    (WORK / 'new_standardized_records_14200_3.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # summary
    import collections
    summ = {
        'formal_n': len(out['formal']), 'reserve_n': len(out['reserve']),
        'formal_mask_kinds': dict(collections.Counter(x['mask_kind'] for x in out['formal'])),
        'reserve_mask_kinds': dict(collections.Counter(x['mask_kind'] for x in out['reserve'])),
        'formal_dims_resized': sum(1 for x in out['formal'] if x['resized']),
        'reserve_dims_resized': sum(1 for x in out['reserve'] if x['resized']),
        'new_sample_ids_unique': len(all_new) == 33,
    }
    (WORK / 'new_standardized_summary_14200_3.json').write_text(
        json.dumps(summ, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summ, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
