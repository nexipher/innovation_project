#!/usr/bin/env python3
"""§14.200.3 Stage 3: assemble the frozen formal 2000 + reserve 200 dataset.

- Applies local visual pre-review classifications (keeping original auto
  classification + visual pre-review + delegated decision provenance separate).
- Applies the 20 delegated decisions.
- Applies additional Columbia exact auth-tile duplicate removals/replacements.
- Copies unchanged standardized assets; copies 33 new standardized assets.
- Preserves original formal batch/order slots and reserve_order slots.
- Writes manifests, truth, anonymized inputs, provenance, localization-scope
  report, content report, mask validation, replacement mapping, review status.
"""
from __future__ import annotations
import collections, copy, csv, hashlib, json, math, os, shutil, sys
from datetime import datetime
from pathlib import Path
import numpy as np

ROOT = Path('/root/autodl-tmp/innovation_project')
OLD = ROOT / 'dataset/benchmark2000_v1_candidate'
OUT = ROOT / 'dataset/benchmark2000_v1'
OLD_WORK = ROOT / 'sft_data/benchmark2000_selection_14200_2_20261226/work'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
ANA = EXP / 'analysis'
NEW_STD = WORK / 'new_std_14200_3'
CONTENT_LABELS = {
    'person_face': '人物、人脸', 'document_text': '文档、票据、海报、场景文字',
    'nature_animals_plants': '风景、动物、植物',
    'architecture_city_transport': '建筑、城市、交通',
    'products_food_indoor': '商品、食物、室内物品',
    'activity_sports_news_complex': '活动、体育、新闻、复杂合成'}
CONTENT_CLASSES = list(CONTENT_LABELS)

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''):
            h.update(ch)
    return h.hexdigest()

def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def jwrite(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')

def csv_write(p, rows, fields=None):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with open(p, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(rows)

def area_bin(a):
    if a is None:
        return 'not_applicable_weak_or_none'
    if a < 0.02: return 'small_lt_0.02'
    if a <= 0.15: return 'medium_0.02_to_0.15'
    return 'large_gt_0.15'

def main():
    if OUT.exists():
        raise RuntimeError(f'frozen output already exists: {OUT}')
    t0 = now()
    plan = jload(WORK / 'replacement_plan_14200_3.json')
    resolved = jload(WORK / 'resolved2200_normalized_14200_3.json')['rows']
    old_ext = jload(OLD_WORK / 'extracted_records.json')
    old_man_formal = jload(OLD / 'manifests/candidate_manifest.json')
    old_man_reserve = jload(OLD / 'manifests/reserve_manifest.json')
    old_man = {r['sample_id']: r for r in old_man_formal + old_man_reserve}
    formal_order = [r['sample_id'] for r in old_man_formal]
    reserve_order_sids = [r['sample_id'] for r in old_man_reserve]
    rich = {}
    for role in ('formal', 'reserve'):
        for it in old_ext[role]:
            rich[it['sample_id']] = copy.deepcopy(it)
    # merge batch/order/reserve_order into rich
    for sid, r in rich.items():
        mr = old_man[sid]
        for k in ('batch', 'order', 'reserve_order'):
            r[k] = mr.get(k)
    # source map
    smap = jload(WORK / 'columbia_splc_source_map_full_14200_3.json')['splc_map']
    # new standardized records keyed by candidate_id
    new_std = jload(WORK / 'new_standardized_records_14200_3.json')
    new_by_cid = {}
    for role in ('formal', 'reserve'):
        for r in new_std[role]:
            new_by_cid[r['candidate_id']] = copy.deepcopy(r)
    assert len(new_by_cid) == 33
    # plan lookups
    dec_app = plan['decision_application']
    removed_slot_ids = {x['sample_id'] for x in plan['removed_formal_slots']}
    repl_by_slot = {x['slot']['sample_id']: x for x in plan['formal_replacements']}
    refill_assignments = plan['reserve_refill_assignments']
    refill_by_candidate = {x['candidate_id']: x for x in refill_assignments}
    retired_reserve = set(plan['retired_reserve_sids'])
    consumed_reserve = set(plan['consumed_reserve_sids'])
    keep_local_sids = set(plan['decision_keep_separate_localization_sids'])
    # locate new formal standardized records by candidate_id
    new_formal_by_cid = {r['candidate_id']: r for r in new_std['formal']}
    new_reserve_by_cid = {r['candidate_id']: r for r in new_std['reserve']}

    def apply_sync_resolved(rec):
        """Apply local visual pre-review classification for an existing 2200 item,
        preserving original auto classification separately."""
        sid = rec['sample_id']
        rv = resolved[sid]
        rec['auto_content_class'] = rec.get('content_class')
        rec['auto_content_label'] = CONTENT_LABELS.get(rec.get('content_class'), rec.get('content_class'))
        rec['auto_content_confidence'] = rec.get('content_confidence')
        rec['auto_content_source'] = rec.get('content_source')
        rec['auto_content_flags'] = list(rec.get('content_flags') or [])
        rec['content_class'] = rv['content_class']
        rec['content_label'] = CONTENT_LABELS.get(rv['content_class'], rv['content_class'])
        rec['content_confidence'] = 1.0
        rec['content_source'] = 'local_visual_pre_review_14200_3'
        rec['content_flags'] = []
        rec['visual_pre_review_changed'] = str(rv.get('changed')).lower() == 'true'
        rec['visual_pre_review'] = {
            'source': 'local_visual_pre_review_14200_3',
            'package': 'dataset/benchmark2000_local_decisions.zip::resolved2200.csv',
            'class': rv['content_class'], 'label': CONTENT_LABELS.get(rv['content_class']),
            'changed_from_auto': rec['visual_pre_review_changed'],
            'review_status': rv.get('review'),
            'decision_short': rv.get('decision'),
            'note': rv.get('note'),
            'mean_luma': rv.get('mean_luma'), 'std_luma': rv.get('std_luma'),
            'workbench_index': int(rv.get('index')) if rv.get('index') else None,
        }
        return rec

    def apply_new_raw_visual(rec, visual_class, note, source_kind='assistant_visual_pre_review_14200_3'):
        """Ensure new raw standardized record has separate auto and visual fields."""
        rec['auto_content_class'] = rec.get('auto_content_class_original', rec.get('content_class'))
        rec['auto_content_label'] = CONTENT_LABELS.get(rec['auto_content_class'], rec['auto_content_class'])
        rec['auto_content_confidence'] = rec.get('auto_content_confidence_original')
        rec['auto_content_source'] = rec.get('auto_content_source_original')
        rec['auto_content_flags'] = rec.get('auto_content_flags_original', [])
        rec['content_class'] = visual_class
        rec['content_label'] = CONTENT_LABELS.get(visual_class, visual_class)
        rec['content_confidence'] = 1.0
        rec['content_source'] = source_kind
        rec['content_flags'] = ['visual_pre_review_manual_14200_3']
        rec['visual_pre_review_changed'] = rec['auto_content_class'] != visual_class
        rec['visual_pre_review'] = {
            'source': source_kind,
            'method': 'contact_sheet_visual_inspection_by_assistant',
            'class': visual_class, 'label': CONTENT_LABELS.get(visual_class),
            'changed_from_auto': rec['visual_pre_review_changed'],
            'note': note,
            'mask_overlay_checked': rec.get('truth_group') == 'T' and rec.get('mask_kind') not in (None, '', 'none'),
        }
        return rec

    def apply_columbia(rec):
        if rec.get('dataset') != 'Columbia':
            return rec
        sid = rec['source_id']
        if rec['truth_group'] == 'R':
            base = f'Columbia:auth:{sid}'
            rec['base_group'] = base
            rec['donor_group'] = ''
            rec['columbia_source_map'] = {
                'role': 'authentic', 'auth_source_tile': sid,
                'background_source_tile': sid, 'patch_source_tile': None,
                'map_file': 'work/columbia_splc_source_map_full_14200_3.json',
            }
        else:
            mp = smap[sid]
            bg = mp['cam1_background']['source_stem']
            donor = mp['cam2_patch']['best_cam2']['source_stem']
            rec['base_group'] = f'Columbia:auth:{bg}'
            rec['donor_group'] = f'Columbia:auth:{donor}'
            rec['columbia_source_map'] = {
                'role': 'spliced', 'background_source_tile': bg,
                'patch_source_tile': donor,
                'background_method': 'direct_pixel_diff_on_edgemask_camera1_region',
                'background_median_abs_diff': mp['cam1_background'].get('median_abs_diff'),
                'patch_inliers': mp['cam2_patch']['best_cam2'].get('inliers'),
                'map_file': 'work/columbia_splc_source_map_full_14200_3.json',
            }
        return rec

    def apply_localization(rec):
        rec['overall_classification_applicable'] = True
        rec['local_classification_applicable'] = True
        rec['imd2020_localization_ambiguous'] = rec['sample_id'] in keep_local_sids
        rec['localization_ambiguity_observation_subset'] = rec['sample_id'] in keep_local_sids
        mk = rec.get('mask_kind') or 'none'
        mq = copy.deepcopy(rec.get('mask_qa')) if rec.get('mask_qa') else None
        subsets = []
        if mk in ('exact_pixel_binary', 'exact_pixel_3level'):
            subsets.append('direct_pixel_mask')
        if mk == 'exact_pixel_request_region':
            subsets.append('request_edit_region')
        if mk == 'polygon_rasterized':
            subsets.append('face_polygon_region')
        if mk == 'weak_boundary_edgemask_rgb':
            subsets.append('columbia_weak_boundary')
        if rec['sample_id'] in keep_local_sids:
            subsets.append('imd2020_localization_ambiguity_observation')
        rec['mask_subsets'] = subsets
        if mq:
            primary_ok = bool(mq.get('bbox_iou_applicable')) and rec['sample_id'] not in keep_local_sids
            rec['bbox_iou_applicable'] = primary_ok
            rec['mask_iou_applicable'] = bool(mq.get('mask_iou_applicable')) and rec['sample_id'] not in keep_local_sids
            rec['localization_primary_metric_eligible'] = primary_ok
            rec['observation_bbox_iou_applicable'] = rec['sample_id'] in keep_local_sids
            rec['observation_mask_iou_applicable'] = rec['sample_id'] in keep_local_sids
            if rec['sample_id'] in keep_local_sids:
                mq['bbox_iou_applicable_main'] = False
                mq['mask_iou_applicable_main'] = False
                mq['bbox_iou_applicable_observation'] = True
                mq['mask_iou_applicable_observation'] = True
                mq['primary_localization_metric_excluded'] = True
                mq['localization_scope_note'] = 'IMD2020 localization ambiguity: keep original mask/classification; bbox/mask IoU reported only in separate observation subset'
                rec['mask_qa'] = mq
            rec['mask_area_ratio'] = mq.get('mask_area_ratio')
            rec['mask_multi_region'] = mq.get('multi_region')
            rec['mask_quality'] = mq.get('localization_quality') or rec.get('mask_quality')
            rec['localization_quality'] = mq.get('localization_quality')
        else:
            rec['bbox_iou_applicable'] = False
            rec['mask_iou_applicable'] = False
            rec['localization_primary_metric_eligible'] = False
            rec['observation_bbox_iou_applicable'] = False
            rec['observation_mask_iou_applicable'] = False
            rec['mask_area_ratio'] = None
            rec['mask_multi_region'] = None
            rec['localization_quality'] = None
        if mk == 'weak_boundary_edgemask_rgb':
            scope = 'columbia_weak_boundary_subset'
        elif rec['sample_id'] in keep_local_sids:
            scope = 'imd2020_localization_ambiguity_observation_subset'
        elif mk == 'exact_pixel_request_region':
            scope = 'request_edit_region_subset'
        elif mk == 'polygon_rasterized':
            scope = 'face_polygon_region_subset'
        elif mk in ('exact_pixel_binary', 'exact_pixel_3level'):
            scope = 'direct_pixel_mask_subset'
        else:
            scope = 'classification_only_no_mask'
        rec['localization_scope'] = scope
        rec['mask_subsets_joined'] = '|'.join(subsets) if subsets else 'none'
        return rec

    def inherit_slot_plan(rec, slot):
        """Replacement inherits formal slot plan/module/truth/batch/order metadata."""
        for k in ('module', 'quota_row', 'subquota', 'planned_dataset', 'planned_truth',
                  'selection_slot', 'slot_pick_order', 'original_quota_dataset',
                  'batch', 'order'):
            if k in slot:
                rec[k] = slot[k]
        rec['reserve_order'] = None
        return rec

    def attach_replacement(rec, rep, slot):
        old_sid = slot['sample_id']
        rec['replacement_for_sample_id'] = old_sid
        rec['replacement_type'] = rep['kind']
        rec['replacement_dataset'] = rep['dataset']
        rec['replacement_source_id'] = rep['source_id']
        rec['replacement_visual_class'] = rep['content_class']
        rec['replacement_visual_note'] = rep['visual_note']
        rec['replacement_decision_source'] = ('delegated_visual_review' if slot['reason_kind'] == 'delegated_review_replace'
                                               else 'extra_columbia_source_tile_dedup')
        if old_sid in dec_app and dec_app[old_sid].get('action') == 'replace':
            d = dec_app[old_sid]
            rec['replacement_group'] = d['group']
            rec['replacement_reason'] = d['reason']
            rec['delegated_decision_for_replaced_slot'] = d
        else:
            rec['replacement_group'] = 'extra_columbia_exact_auth_tile_dedup'
            rec['replacement_reason'] = ('extra Columbia exact auth source-tile duplicate '
                                         '(background or camera2 patch donor reuse) outside delegated 20 decisions')
        rec['changed_in_14200_3'] = True
        rec['new_raw_in_14200_3'] = rep['kind'] == 'raw_pool'
        rec['substitution'] = True
        rec['substitution_note'] = (f"§14.200.3 replacement for slot {old_sid} "
                                    f"({slot['reason_kind']}); actual dataset={rep['dataset']}")
        return rec

    def make_formal():
        out = []
        for old_sid in formal_order:
            if old_sid not in removed_slot_ids:
                rec = copy.deepcopy(rich[old_sid])
                rec['role'] = 'formal'
                rec['image'] = f'images/{old_sid}.jpg'
                rec['mask_rel'] = f'masks/{old_sid}.png' if rich[old_sid].get('mask_rel') else None
                apply_sync_resolved(rec)
                apply_columbia(rec)
                rec['changed_in_14200_3'] = False
                rec['new_raw_in_14200_3'] = False
                rec['replacement_for_sample_id'] = None
                rec['replacement_type'] = None
                rec['delegated_decision'] = dec_app.get(old_sid)
                apply_localization(rec)
                out.append(rec)
                continue
            slot = next(s for s in plan['removed_formal_slots'] if s['sample_id'] == old_sid)
            rep = repl_by_slot[old_sid]
            if rep['kind'] == 'reserve_promote':
                nsid = rep['sample_id']
                rec = copy.deepcopy(rich[nsid])
                rec['role'] = 'formal'
                rec['image'] = f'images/{nsid}.jpg'
                rec['mask_rel'] = f'masks/{nsid}.png' if rich[nsid].get('mask_rel') else None
                inherit_slot_plan(rec, slot)
                apply_sync_resolved(rec)
                apply_columbia(rec)
                attach_replacement(rec, rep, slot)
                rec['delegated_decision'] = dec_app.get(nsid)
                apply_localization(rec)
                out.append(rec)
            elif rep['kind'] == 'raw_pool':
                nrec = copy.deepcopy(new_formal_by_cid[rep['candidate_id']])
                nrec['role'] = 'formal'
                nrec['image'] = f"images/{nrec['sample_id']}.jpg"
                nrec['mask_rel'] = f"masks/{nrec['sample_id']}.png" if nrec.get('mask_qa') else None
                inherit_slot_plan(nrec, slot)
                apply_new_raw_visual(nrec, rep['content_class'], rep['visual_note'])
                apply_columbia(nrec)
                attach_replacement(nrec, rep, slot)
                nrec['delegated_decision'] = dec_app.get(nrec['sample_id'])
                apply_localization(nrec)
                out.append(nrec)
            else:
                raise RuntimeError(rep)
        out.sort(key=lambda r: (int(r['batch']), int(r['order'])))
        assert len(out) == 2000
        assert [int(r['order']) for r in out] == list(range(1, 2001)) or len({(r['batch'], r['order']) for r in out}) == 2000
        return out

    def make_reserve():
        out = []
        for old_sid in reserve_order_sids:
            if old_sid in retired_reserve or old_sid in consumed_reserve:
                continue
            rec = copy.deepcopy(rich[old_sid])
            rec['role'] = 'reserve'
            rec['image'] = f'reserve/images/{old_sid}.jpg'
            rec['mask_rel'] = f'reserve/masks/{old_sid}.png' if rich[old_sid].get('mask_rel') else None
            rec['reserve_order'] = int(old_man[old_sid]['reserve_order'])
            rec['batch'] = None
            rec['order'] = rec['reserve_order']
            apply_sync_resolved(rec)
            apply_columbia(rec)
            rec['changed_in_14200_3'] = False
            rec['new_raw_in_14200_3'] = False
            rec['replacement_for_sample_id'] = None
            rec['replacement_type'] = None
            rec['delegated_decision'] = dec_app.get(old_sid)
            apply_localization(rec)
            out.append(rec)
        # add raw refills
        for it in refill_assignments:
            vac = it['assigned_vacant_reserve_slot']
            nrec = copy.deepcopy(new_reserve_by_cid[it['candidate_id']])
            nrec['role'] = 'reserve'
            nrec['image'] = f"reserve/images/{nrec['sample_id']}.jpg"
            nrec['mask_rel'] = f"reserve/masks/{nrec['sample_id']}.png" if nrec.get('mask_qa') else None
            nrec['reserve_order'] = int(vac['reserve_order'])
            nrec['batch'] = None
            nrec['order'] = nrec['reserve_order']
            for k in ('module', 'quota_row', 'subquota', 'planned_dataset', 'planned_truth',
                      'selection_slot', 'slot_pick_order', 'original_quota_dataset'):
                if k in vac:
                    nrec[k] = vac[k]
            apply_new_raw_visual(nrec, it['content_class'], it['visual_note'])
            apply_columbia(nrec)
            nrec['changed_in_14200_3'] = True
            nrec['new_raw_in_14200_3'] = True
            nrec['replacement_for_sample_id'] = None
            nrec['replacement_type'] = 'reserve_raw_refill'
            nrec['replacement_decision_source'] = 'reserve_replenishment_14200_3'
            nrec['replacement_group'] = 'reserve_refill'
            nrec['replacement_reason'] = (f"§14.200.3 reserve refill for vacant reserve slot "
                                          f"{vac['old_sample_id']} ({vac['why']})")
            nrec['refill_for_vacant_reserve_sample_id'] = vac['old_sample_id']
            nrec['refill_vacancy_reason'] = vac['why']
            nrec['substitution'] = True
            nrec['substitution_note'] = (f"§14.200.3 reserve refill for vacant reserve slot "
                                         f"{vac['old_sample_id']} ({vac['why']}); actual dataset={it['dataset']}")
            nrec['delegated_decision'] = dec_app.get(nrec['sample_id'])
            apply_localization(nrec)
            out.append(nrec)
        out.sort(key=lambda r: int(r['reserve_order']))
        assert len(out) == 200
        assert sorted(int(r['reserve_order']) for r in out) == list(range(1, 201))
        return out

    formal = make_formal()
    reserve = make_reserve()
    # ---------------- reviews / flags (provisional; stage4 updates near-duplicate flags)
    def compute_review(rec):
        sid = rec['sample_id']
        reasons = []
        mf = set(rec.get('mask_flags') or [])
        if mf & {'mask_near_full', 'mask_large_gt80pct'} or (
                rec.get('mask_area_ratio') is not None and rec['mask_area_ratio'] >= 0.80):
            reasons.append('mask_large_or_full_region_ge80pct')
        qf = set(rec.get('quality_flags') or [])
        if 'very_dark' in qf:
            reasons.append('image_very_dark')
        if 'very_bright' in qf and rec['dataset'] != 'AIForge-Doc-v2':
            reasons.append('image_very_bright_non_document')
        if rec.get('truth_group') in ('T', 'E') and (rec.get('mask_kind') in (None, 'none', '')):
            reasons.append('missing_mask')
        if rec.get('mask_kind') == 'none' and rec.get('truth_group') in ('T', 'E'):
            reasons.append('missing_mask')
        soft = sorted(set(list(rec.get('mask_flags') or []) + list(rec.get('quality_flags') or [])
                          + ([ 'original_auto_content_low_confidence' ]
                             if (rec.get('auto_content_confidence') is not None and
                                 float(rec['auto_content_confidence']) < 0.30) else [])))
        status = 'needs_human' if reasons else ('pass_with_notes' if soft else 'pass')
        rec['auto_check_status'] = status
        rec['auto_check_passed'] = len(reasons) == 0
        rec['auto_check_serious_reasons'] = reasons
        rec['auto_informational_flags'] = soft
        rec['needs_human_decision'] = bool(reasons)
        rec['decision_reasons'] = reasons
        rec['near_duplicate_suspected'] = False
        rec['near_duplicate_matches'] = []
        rec['visual_pre_review_status'] = '已预审'
        return rec
    for rec in formal + reserve:
        compute_review(rec)
    # ---------------- copy files
    OUT.mkdir(parents=True)
    for sub in ('images', 'masks', 'reserve/images', 'reserve/masks'):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    def copy_image_for(rec, role):
        sid = rec['sample_id']
        if rec.get('new_raw_in_14200_3') or (rec.get('replacement_type') in ('raw_pool',) ):
            src_img = NEW_STD / rec['image'] if rec['role'] == 'formal' else NEW_STD / rec['image']
            # new_std path for reserve is reserve/images/...; raw formal images/...
        # explicit source path based on provenance
        if rec.get('new_raw_in_14200_3'):
            src_img = NEW_STD / f"images/{sid}.jpg" if role == 'formal' else NEW_STD / f"reserve/images/{sid}.jpg"
            src_mask = (NEW_STD / f"masks/{sid}.png" if role == 'formal' else NEW_STD / f"reserve/masks/{sid}.png") if rec.get('mask_rel') else None
        elif rec.get('replacement_type') == 'reserve_promote':
            src_img = OLD / 'reserve/images' / f'{sid}.jpg'
            src_mask = OLD / 'reserve/masks' / f'{sid}.png' if rec.get('mask_rel') else None
        elif role == 'reserve':
            src_img = OLD / 'reserve/images' / f'{sid}.jpg'
            src_mask = OLD / 'reserve/masks' / f'{sid}.png' if rec.get('mask_rel') else None
        else:
            src_img = OLD / 'images' / f'{sid}.jpg'
            src_mask = OLD / 'masks' / f'{sid}.png' if rec.get('mask_rel') else None
        dst_img = OUT / (f'images/{sid}.jpg' if role == 'formal' else f'reserve/images/{sid}.jpg')
        dst_mask = OUT / (f'masks/{sid}.png' if role == 'formal' else f'reserve/masks/{sid}.png') if rec.get('mask_rel') else None
        if not src_img.exists():
            raise FileNotFoundError(src_img)
        shutil.copy2(src_img, dst_img)
        if src_mask is not None:
            if not src_mask.exists():
                raise FileNotFoundError(src_mask)
            shutil.copy2(src_mask, dst_mask)
        # verify standardized sha
        if sha_file(dst_img) != rec['final_image_sha256']:
            raise RuntimeError(f'final image sha mismatch {sid}')
        if rec.get('mask_qa'):
            if sha_file(dst_mask) != rec['mask_qa']['mask_final_sha256']:
                raise RuntimeError(f'mask sha mismatch {sid}')
    for rec in formal:
        copy_image_for(rec, 'formal')
    for rec in reserve:
        copy_image_for(rec, 'reserve')
    # ---------------- checks on quotas/batches
    def cnt(rows, key):
        return dict(collections.Counter(key(r) if callable(key) else r[key] for r in rows))
    checks = {
        'formal_n': len(formal), 'reserve_n': len(reserve),
        'formal_truth': cnt(formal, 'truth_group'), 'reserve_truth': cnt(reserve, 'truth_group'),
        'formal_module_truth': {f'{k[0]}|{k[1]}': v for k, v in collections.Counter(
            (r['module'], r['truth_group']) for r in formal).items()},
        'reserve_module_truth': {f'{k[0]}|{k[1]}': v for k, v in collections.Counter(
            (r['module'], r['truth_group']) for r in reserve).items()},
        'formal_content_visual': cnt(formal, 'content_class'),
        'reserve_content_visual': cnt(reserve, 'content_class'),
        'formal_dataset': cnt(formal, 'dataset'),
        'reserve_dataset': cnt(reserve, 'dataset'),
        'formal_history_unseen': sum(1 for r in formal if r.get('history_unseen_dataset')),
        'reserve_history_unseen': sum(1 for r in reserve if r.get('history_unseen_dataset')),
        'formal_mask_kind': cnt([r for r in formal if r.get('mask_kind') not in (None, 'none')], 'mask_kind'),
        'reserve_mask_kind': cnt([r for r in reserve if r.get('mask_kind') not in (None, 'none')], 'mask_kind'),
        'formal_masks_n': sum(1 for r in formal if r.get('mask_kind') not in (None, 'none')),
        'reserve_masks_n': sum(1 for r in reserve if r.get('mask_kind') not in (None, 'none')),
    }
    # assert main quotas
    assert checks['formal_truth'] == {'R': 800, 'G': 400, 'T': 650, 'E': 150}, checks['formal_truth']
    assert checks['formal_module_truth'] == {
        'M1_whole_400|R': 200, 'M1_whole_400|G': 200,
        'M2_local_600|R': 250, 'M2_local_600|T': 350,
        'M3_cross_1000|R': 350, 'M3_cross_1000|G': 200, 'M3_cross_1000|T': 300, 'M3_cross_1000|E': 150}, checks['formal_module_truth']
    assert checks['reserve_truth'] == {'R': 80, 'G': 40, 'T': 65, 'E': 15}, checks['reserve_truth']
    assert checks['reserve_module_truth'] == {
        'M1_whole_400|R': 20, 'M1_whole_400|G': 20,
        'M2_local_600|R': 25, 'M2_local_600|T': 35,
        'M3_cross_1000|R': 35, 'M3_cross_1000|G': 20, 'M3_cross_1000|T': 30, 'M3_cross_1000|E': 15}, checks['reserve_module_truth']
    assert checks['formal_content_visual'] == {
        'person_face': 468, 'document_text': 218, 'nature_animals_plants': 332,
        'architecture_city_transport': 336, 'products_food_indoor': 311,
        'activity_sports_news_complex': 335}, checks['formal_content_visual']
    assert checks['formal_history_unseen'] >= 400, checks['formal_history_unseen']
    assert checks['formal_masks_n'] == 800 and checks['reserve_masks_n'] == 80, (checks['formal_masks_n'], checks['reserve_masks_n'])
    # batches
    batches = []
    for b in range(1, 101):
        arr = [r for r in formal if int(r['batch']) == b]
        assert len(arr) == 20, (b, len(arr))
        arr.sort(key=lambda r: int(r['order']))
        batches.append({
            'batch': b, 'n': len(arr), 'sample_ids': [r['sample_id'] for r in arr],
            'modules': dict(collections.Counter(r['module'] for r in arr)),
            'truth': dict(collections.Counter(r['truth_group'] for r in arr)),
            'datasets': dict(collections.Counter(r['dataset'] for r in arr)),
        })
    assert len({(r['sample_id']) for r in formal}) == 2000
    assert len({(r['sample_id']) for r in reserve}) == 200
    assert len({r['sample_id'] for r in formal} | {r['sample_id'] for r in reserve}) == 2200
    # ---------------- flatten manifest columns
    base_cols = ['sample_id', 'role', 'candidate_id', 'module', 'quota_row', 'subquota',
                 'planned_dataset', 'dataset', 'subsource', 'planned_truth', 'truth_group',
                 'label', 'local', 'content_class', 'content_label', 'content_confidence',
                 'content_source', 'content_flags', 'era_year', 'era_bin', 'generator',
                 'edit_method', 'edit_detail', 'source_id', 'source_key', 'base_group',
                 'donor_group', 'history_unseen_dataset', 'batch', 'order', 'reserve_order',
                 'image', 'mask_rel', 'original_width', 'original_height', 'final_width',
                 'final_height', 'original_format', 'resized', 'scale',
                 'original_image_sha256', 'final_image_sha256', 'mask_kind', 'mask_quality',
                 'mask_area_ratio', 'mask_multi_region', 'bbox_iou_applicable',
                 'mask_iou_applicable', 'auto_check_status', 'auto_check_passed',
                 'needs_human_decision', 'decision_reasons', 'near_duplicate_suspected',
                 'reference_available', 'substitution', 'substitution_note',
                 'quality_flags', 'mask_flags']
    new_cols = ['auto_content_class', 'auto_content_label', 'auto_content_confidence',
                'auto_content_source', 'visual_pre_review_source', 'visual_pre_review_changed',
                'delegated_decision_applied', 'delegated_decision_action',
                'delegated_decision_group', 'delegated_decision_reason',
                'delegated_decision_preferred_sample_id',
                'replacement_for_sample_id', 'replacement_type', 'replacement_reason',
                'replacement_group', 'replacement_decision_source',
                'changed_in_14200_3', 'new_raw_in_14200_3',
                'localization_scope', 'mask_subsets_joined', 'imd2020_localization_ambiguous',
                'bbox_iou_applicable_observation', 'mask_iou_applicable_observation',
                'columbia_cam1_background_source', 'columbia_cam2_patch_source']
    all_cols = base_cols + new_cols
    def flatten(rec, role):
        d = {k: rec.get(k) for k in base_cols}
        d['role'] = role
        d['mask_area_ratio'] = rec.get('mask_area_ratio')
        d['mask_multi_region'] = rec.get('mask_multi_region')
        d['bbox_iou_applicable'] = rec.get('bbox_iou_applicable')
        d['mask_iou_applicable'] = rec.get('mask_iou_applicable')
        d['reference_available'] = bool((rec.get('reference_qa') or {}).get('ref_available'))
        d['history_unseen_dataset'] = bool(rec.get('history_unseen_dataset'))
        d['substitution'] = bool(rec.get('substitution', False))
        d['quality_flags'] = rec.get('quality_flags', [])
        d['mask_flags'] = rec.get('mask_flags', [])
        d['auto_check_passed'] = rec.get('auto_check_passed')
        d['needs_human_decision'] = rec.get('needs_human_decision')
        d['decision_reasons'] = rec.get('decision_reasons', [])
        d['near_duplicate_suspected'] = rec.get('near_duplicate_suspected', False)
        d['auto_content_class'] = rec.get('auto_content_class')
        d['auto_content_label'] = rec.get('auto_content_label')
        d['auto_content_confidence'] = rec.get('auto_content_confidence')
        d['auto_content_source'] = rec.get('auto_content_source')
        d['visual_pre_review_source'] = (rec.get('visual_pre_review') or {}).get('source')
        d['visual_pre_review_changed'] = rec.get('visual_pre_review_changed')
        dd = rec.get('delegated_decision') or {}
        d['delegated_decision_applied'] = bool(dd.get('applied')) if dd else False
        d['delegated_decision_action'] = dd.get('action') if dd else None
        d['delegated_decision_group'] = dd.get('group') if dd else None
        d['delegated_decision_reason'] = dd.get('reason') if dd else None
        d['delegated_decision_preferred_sample_id'] = dd.get('preferred_sample_id') if dd else None
        d['columbia_cam1_background_source'] = (rec.get('columbia_source_map') or {}).get('background_source_tile')
        d['columbia_cam2_patch_source'] = (rec.get('columbia_source_map') or {}).get('patch_source_tile')
        # ensure json serializable values of lists remain
        return d
    cand_flat = [flatten(r, 'formal') for r in formal]
    res_flat = [flatten(r, 'reserve') for r in reserve]
    jwrite(OUT / 'manifests/candidate_manifest.json', cand_flat)
    jwrite(OUT / 'manifests/reserve_manifest.json', res_flat)
    csv_write(OUT / 'manifests/candidate_manifest.csv', cand_flat, all_cols)
    csv_write(OUT / 'manifests/reserve_manifest.csv', res_flat, all_cols)
    # ---------------- truth records
    def truth_rec(rec, role):
        out = {
            'sample_id': rec['sample_id'], 'role': role,
            'candidate_id': rec.get('candidate_id'),
            'image': rec.get('image'), 'mask': rec.get('mask_rel'),
            'batch': rec.get('batch'), 'order': rec.get('order'),
            'reserve_order': rec.get('reserve_order'),
            'module': rec.get('module'), 'quota_row': rec.get('quota_row'),
            'subquota': rec.get('subquota'), 'planned_dataset': rec.get('planned_dataset'),
            'dataset': rec.get('dataset'), 'subsource': rec.get('subsource'),
            'planned_truth': rec.get('planned_truth'),
            'truth_group': rec.get('truth_group'), 'label': rec.get('label'),
            'local': rec.get('local'), 'overall_truth': rec.get('label'),
            'local_truth': rec.get('local'),
            'content_class': rec.get('content_class'),
            'content_label': CONTENT_LABELS.get(rec.get('content_class'), rec.get('content_class')),
            'content_confidence': rec.get('content_confidence'),
            'content_source': rec.get('content_source'),
            'content_flags': rec.get('content_flags', []),
            'auto_content_class': rec.get('auto_content_class'),
            'auto_content_label': rec.get('auto_content_label'),
            'auto_content_confidence': rec.get('auto_content_confidence'),
            'auto_content_source': rec.get('auto_content_source'),
            'auto_content_flags': rec.get('auto_content_flags', []),
            'visual_pre_review': rec.get('visual_pre_review'),
            'visual_pre_review_changed': rec.get('visual_pre_review_changed'),
            'delegated_decision': rec.get('delegated_decision'),
            'replacement_for_sample_id': rec.get('replacement_for_sample_id'),
            'replacement_type': rec.get('replacement_type'),
            'replacement_dataset': rec.get('replacement_dataset'),
            'replacement_source_id': rec.get('replacement_source_id'),
            'replacement_visual_class': rec.get('replacement_visual_class'),
            'replacement_visual_note': rec.get('replacement_visual_note'),
            'replacement_group': rec.get('replacement_group'),
            'replacement_reason': rec.get('replacement_reason'),
            'replacement_decision_source': rec.get('replacement_decision_source'),
            'changed_in_14200_3': rec.get('changed_in_14200_3'),
            'new_raw_in_14200_3': rec.get('new_raw_in_14200_3'),
            'era_year': rec.get('era_year'), 'era_bin': rec.get('era_bin'),
            'era_basis': rec.get('era_basis'),
            'generator': rec.get('generator'), 'edit_method': rec.get('edit_method'),
            'edit_detail': rec.get('edit_detail'),
            'source_id': rec.get('source_id'), 'source_key': rec.get('source_key'),
            'base_group': rec.get('base_group'), 'donor_group': rec.get('donor_group'),
            'columbia_source_map': rec.get('columbia_source_map'),
            'history_unseen_dataset': rec.get('history_unseen_dataset'),
            'substitution': rec.get('substitution', False),
            'substitution_note': rec.get('substitution_note', ''),
            'original_width': rec.get('original_width'), 'original_height': rec.get('original_height'),
            'original_display_width': rec.get('display_original_width'),
            'original_display_height': rec.get('display_original_height'),
            'original_format': rec.get('original_format'),
            'original_exif_orientation': rec.get('original_exif_orientation'),
            'resized': rec.get('resized'), 'scale': rec.get('scale'),
            'final_width': rec.get('final_width'), 'final_height': rec.get('final_height'),
            'processing': rec.get('processing'),
            'original_image_sha256': rec.get('original_image_sha256'),
            'final_image_sha256': rec.get('final_image_sha256'),
            'mask_kind': rec.get('mask_kind'), 'mask_quality': rec.get('mask_quality'),
            'mask_rel': rec.get('mask_rel'), 'mask_qa': rec.get('mask_qa'),
            'mask_flags': rec.get('mask_flags', []),
            'quality_flags': rec.get('quality_flags', []),
            'mask_area_ratio': rec.get('mask_area_ratio'),
            'mask_multi_region': rec.get('mask_multi_region'),
            'bbox_iou_applicable': rec.get('bbox_iou_applicable'),
            'mask_iou_applicable': rec.get('mask_iou_applicable'),
            'localization_primary_metric_eligible': rec.get('localization_primary_metric_eligible'),
            'observation_bbox_iou_applicable': rec.get('observation_bbox_iou_applicable'),
            'observation_mask_iou_applicable': rec.get('observation_mask_iou_applicable'),
            'localization_scope': rec.get('localization_scope'),
            'mask_subsets': rec.get('mask_subsets', []),
            'mask_subsets_joined': rec.get('mask_subsets_joined'),
            'imd2020_localization_ambiguous': rec.get('imd2020_localization_ambiguous', False),
            'localization_ambiguity_observation_subset': rec.get('localization_ambiguity_observation_subset', False),
            'local_classification_applicable': True,
            'overall_classification_applicable': True,
            'localization_quality': rec.get('localization_quality'),
            'reference_available': bool((rec.get('reference_qa') or {}).get('ref_available')),
            'reference_sha256': (rec.get('reference_qa') or {}).get('ref_sha256'),
            'meta': rec.get('meta', {}),
            'auto_check_status': rec.get('auto_check_status'),
            'auto_check_passed': rec.get('auto_check_passed'),
            'auto_check_serious_reasons': rec.get('auto_check_serious_reasons', []),
            'auto_informational_flags': rec.get('auto_informational_flags', []),
            'needs_human_decision': rec.get('needs_human_decision'),
            'decision_reasons': rec.get('decision_reasons', []),
            'near_duplicate_suspected': rec.get('near_duplicate_suspected', False),
            'near_duplicate_matches': rec.get('near_duplicate_matches', []),
            'visual_pre_review_status': rec.get('visual_pre_review_status'),
        }
        if rec.get('new_raw_in_14200_3'):
            out['pool_raw_descriptor_preserved'] = True
        return out
    truth_formal = [truth_rec(r, 'formal') for r in formal]
    truth_reserve = [truth_rec(r, 'reserve') for r in reserve]
    jwrite(OUT / 'truth.json', truth_formal)
    jwrite(OUT / 'reserve/truth.json', truth_reserve)
    # ---------------- anonymized inputs
    inputs = [{'sample_id': r['sample_id'], 'image': r['image'],
               'batch': int(r['batch']), 'order': int(r['order'])} for r in formal]
    reserve_inputs = [{'sample_id': r['sample_id'], 'image': r['image'],
                       'reserve_order': int(r['reserve_order'])} for r in reserve]
    jwrite(OUT / 'inputs.json', inputs)
    jwrite(OUT / 'reserve/inputs.json', reserve_inputs)
    # ---------------- provenance
    prov = {'schema': 'source_provenance_14200_3/1', 'created_at': now(),
            'formal': {}, 'reserve': {}}
    for role, arr in (('formal', formal), ('reserve', reserve)):
        for rec in arr:
            prov[role][rec['sample_id']] = {
                'candidate_id': rec.get('candidate_id'), 'dataset': rec.get('dataset'),
                'source_id': rec.get('source_id'), 'source_key': rec.get('source_key'),
                'raw': rec.get('raw'), 'mask': rec.get('mask'), 'reference': rec.get('reference'),
                'meta': rec.get('meta', {}), 'pre_flags': rec.get('pre_flags', []),
                'substitution': rec.get('substitution', False),
                'substitution_note': rec.get('substitution_note', ''),
                'quota_row': rec.get('quota_row'), 'module': rec.get('module'),
                'subquota': rec.get('subquota'),
                'replacement_for_sample_id': rec.get('replacement_for_sample_id'),
                'replacement_type': rec.get('replacement_type'),
                'replacement_decision_source': rec.get('replacement_decision_source'),
                'columbia_source_map': rec.get('columbia_source_map'),
                'visual_pre_review': rec.get('visual_pre_review'),
                'auto_content_class': rec.get('auto_content_class'),
                'delegated_decision': rec.get('delegated_decision'),
            }
    jwrite(OUT / 'offline/source_provenance.json', prov)
    # ---------------- batches
    jwrite(OUT / 'manifests/batches.json', {
        'schema': 'batches_14200_3/1', 'created_at': now(),
        'note': '100 batches x20; original §14.200.2 batch/order slots preserved; replacements inherit slot batch/order; module/truth balance unchanged.',
        'batches': batches})
    # ---------------- preprocessing manifest
    prep_rows = []
    for role, arr in (('formal', formal), ('reserve', reserve)):
        for rec in arr:
            mq = rec.get('mask_qa') or {}
            prep_rows.append({
                'role': role, 'sample_id': rec['sample_id'], 'candidate_id': rec.get('candidate_id'),
                'dataset': rec.get('dataset'), 'source_id': rec.get('source_id'),
                'raw_kind': (rec.get('raw') or {}).get('kind'),
                'original_format': rec.get('original_format'),
                'original_width': rec.get('original_width'), 'original_height': rec.get('original_height'),
                'original_exif_orientation': rec.get('original_exif_orientation'),
                'resized': rec.get('resized'), 'scale': rec.get('scale'),
                'final_width': rec.get('final_width'), 'final_height': rec.get('final_height'),
                'processing': rec.get('processing'),
                'original_image_sha256': rec.get('original_image_sha256'),
                'final_image_sha256': rec.get('final_image_sha256'),
                'mask_kind': rec.get('mask_kind'), 'mask_quality': rec.get('mask_quality'),
                'mask_final_sha256': mq.get('mask_final_sha256'),
                'mask_final_width': mq.get('mask_final_width'), 'mask_final_height': mq.get('mask_final_height'),
                'mask_area_ratio': mq.get('mask_area_ratio'), 'mask_multi_region': mq.get('multi_region'),
                'mask_original_sha256': mq.get('mask_original_sha256'),
                'mask_processing': ('nearest_neighbour_same_transform' if mq else 'none'),
                'reference_available': bool((rec.get('reference_qa') or {}).get('ref_available')),
                'reference_sha256': (rec.get('reference_qa') or {}).get('ref_sha256'),
                'replacement_type': rec.get('replacement_type'),
            })
    csv_write(OUT / 'manifests/preprocessing_manifest.csv', prep_rows,
              fields=list(prep_rows[0].keys()))
    # ---------------- mask validation report
    def role_mask_report(rows):
        masks = [r for r in rows if r.get('mask_kind') not in (None, 'none')]
        area_vals = [r['mask_area_ratio'] for r in masks if r.get('mask_area_ratio') is not None]
        bins = collections.Counter(area_bin(r.get('mask_area_ratio')) for r in masks)
        kinds = collections.Counter(r['mask_kind'] for r in masks)
        quals = collections.Counter(r.get('mask_quality') for r in masks)
        large80 = [r['sample_id'] for r in masks if r.get('mask_area_ratio') is not None and r['mask_area_ratio'] >= 0.80]
        near_full = [r['sample_id'] for r in masks if r.get('mask_area_ratio') is not None and r['mask_area_ratio'] >= 0.95]
        multi = sum(1 for r in masks if r.get('mask_multi_region'))
        return {
            'n_images': len(rows), 'n_masks': len(masks),
            'mask_kind_counts': dict(kinds), 'mask_quality_counts': dict(quals),
            'area_ratio_quantiles': ({str(q): round(float(np.percentile(area_vals, int(q))), 6)
                                      for q in (0, 1, 5, 25, 50, 75, 95, 99, 100)} if area_vals else {}),
            'area_bins': dict(bins),
            'multi_region_masks': multi, 'single_region_masks': len(masks) - multi,
            'bbox_iou_applicable': sum(1 for r in masks if r.get('bbox_iou_applicable')),
            'mask_iou_applicable': sum(1 for r in masks if r.get('mask_iou_applicable')),
            'bbox_iou_applicable_observation_only': sum(1 for r in masks if r.get('observation_bbox_iou_applicable')),
            'mask_iou_applicable_observation_only': sum(1 for r in masks if r.get('observation_mask_iou_applicable')),
            'exact_binary_pixel_masks': kinds.get('exact_pixel_binary', 0),
            'exact_3level_pixel_masks': kinds.get('exact_pixel_3level', 0),
            'request_region_pixel_masks': kinds.get('exact_pixel_request_region', 0),
            'polygon_rasterized_masks': kinds.get('polygon_rasterized', 0),
            'weak_boundary_edgemask_rgb': kinds.get('weak_boundary_edgemask_rgb', 0),
            'near_full_ge95_masks': near_full, 'near_full_ge95_n': len(near_full),
            'large_gt80pct_masks': large80, 'large_gt80pct_n': len(large80),
            'mask_area_min': min(area_vals) if area_vals else None,
            'mask_area_max': max(area_vals) if area_vals else None,
        }
    mask_rep = {
        'schema': 'mask_validation_report_14200_3/1', 'created_at': now(),
        'area_bin_thresholds': {'small': '<0.02', 'medium': '0.02-0.15', 'large': '>0.15'},
        'formal': role_mask_report(formal), 'reserve': role_mask_report(reserve),
        'semantics': {
            'exact_pixel_binary': 'pixel-level binary GT mask (CASIA/COVERAGE/CoCoGlide/IMD2020/AIForge/DocTamper/FFHQ/GAN etc); IMD2020 3 ambiguous samples excluded from primary bbox/mask IoU, kept in observation subset',
            'exact_pixel_3level': 'Korus 3-level GT (0/128/255), pixel mask',
            'exact_pixel_request_region': 'request edit region mask (FakeFlickr/EditBench), pixel-level request region not exact pixel tamper boundary',
            'polygon_rasterized': 'OpenForensics face polygon region rasterized, not exact edit mask',
            'weak_boundary_edgemask_rgb': 'Columbia 4-color region/edge weak annotation; not binary exact mask; bbox/mask IoU not claimed',
        }
    }
    jwrite(OUT / 'manifests/mask_validation_report.json', mask_rep)
    jwrite(ANA / 'mask_validation_report.json', mask_rep)
    # ---------------- localization scope report
    def subset_stats(role, arr, pred):
        sub = [r for r in arr if pred(r)]
        return {
            'n': len(sub), 'sample_ids': [r['sample_id'] for r in sub],
            'by_truth': dict(collections.Counter(r['truth_group'] for r in sub)),
            'by_module': dict(collections.Counter(r['module'] for r in sub)),
            'by_mask_kind': dict(collections.Counter(r.get('mask_kind') for r in sub)),
            'bbox_iou_applicable_primary': sum(1 for r in sub if r.get('bbox_iou_applicable')),
            'mask_iou_applicable_primary': sum(1 for r in sub if r.get('mask_iou_applicable')),
        }
    def loc_report(role, arr):
        masks = [r for r in arr if r.get('mask_kind') not in (None, 'none')]
        return {
            'role': role,
            'overall_classification_eval_scope': {'n': len(arr), 'note': 'all formal 2000 (or reserve 200); classification applies to R/G/T/E'},
            'local_classification_eval_scope': {'n': len(arr), 'note': 'all formal 2000 (or reserve 200); local truth retained for T/E and R/G negative'},
            'masks_total': len(masks),
            'mask_inventory': dict(collections.Counter(r['mask_kind'] for r in masks)),
            'subsets': {
                'direct_pixel_mask_subset': subset_stats(role, arr, lambda r: r.get('mask_kind') in ('exact_pixel_binary', 'exact_pixel_3level')),
                'request_edit_region_subset': subset_stats(role, arr, lambda r: r.get('mask_kind') == 'exact_pixel_request_region'),
                'face_polygon_region_subset': subset_stats(role, arr, lambda r: r.get('mask_kind') == 'polygon_rasterized'),
                'columbia_weak_boundary_subset': subset_stats(role, arr, lambda r: r.get('mask_kind') == 'weak_boundary_edgemask_rgb'),
                'imd2020_localization_ambiguity_observation_subset': subset_stats(role, arr, lambda r: r.get('imd2020_localization_ambiguous')),
            },
            'primary_localization_metrics_denominators': {
                'bbox_iou_applicable_main': sum(1 for r in masks if r.get('bbox_iou_applicable')),
                'mask_iou_applicable_main': sum(1 for r in masks if r.get('mask_iou_applicable')),
                'excluded_weak_boundary': sum(1 for r in masks if r.get('mask_kind') == 'weak_boundary_edgemask_rgb'),
                'excluded_imd2020_ambiguity_3': sum(1 for r in masks if r.get('imd2020_localization_ambiguous')),
                'note': 'primary bbox/mask IoU denominator excludes Columbia weak edgemask and the 3 IMD2020 localization-ambiguity samples; those 3 are reported only in the observation subset; classification incl. local still applies to all 2000/200.',
            },
        }
    loc_report_obj = {
        'schema': 'localization_scope_report_14200_3/1', 'created_at': now(),
        'formal': loc_report('formal', formal),
        'reserve': loc_report('reserve', reserve),
        'imd2020_localization_ambiguity_sample_ids': sorted(keep_local_sids),
        'definitions': {
            'direct_pixel_mask_subset': 'exact_pixel_binary + exact_pixel_3level masks (includes IMD2020 3 in subset inventory; primary IoU denominator excludes them)',
            'request_edit_region_subset': 'FakeFlickr/EditBench request-region masks; separate from direct exact pixel mask subset',
            'face_polygon_region_subset': 'OpenForensics rasterized face polygon region; not exact edit mask',
            'columbia_weak_boundary_subset': 'Columbia 4-color edgemask; weak boundary, not exact pixel mask/IoU GT',
            'imd2020_localization_ambiguity_observation_subset': '3 IMD2020 samples (index 1149/1160/1177) kept with original image/mask and overall/local classification truth; bbox/mask IoU only in observation subset, not primary localization metrics',
        },
    }
    jwrite(OUT / 'manifests/localization_scope_report.json', loc_report_obj)
    jwrite(ANA / 'localization_scope_report.json', loc_report_obj)
    # ---------------- content classification report
    auto_visual_diff = []
    for role, arr in (('formal', formal), ('reserve', reserve)):
        for r in arr:
            if r.get('auto_content_class') != r.get('content_class'):
                auto_visual_diff.append({'role': role, 'sample_id': r['sample_id'],
                                         'auto_class': r.get('auto_content_class'),
                                         'visual_class': r.get('content_class')})
    content_rep = {
        'schema': 'content_classification_report_14200_3/1', 'created_at': now(),
        'formal_visual_distribution': cnt(formal, 'content_class'),
        'reserve_visual_distribution': cnt(reserve, 'content_class'),
        'formal_visual_distribution_by_module_truth': {
            f'{k[0]}|{k[1]}': dict(v) for k, v in sorted(
                ((k, collections.Counter(r['content_class'] for r in formal if (r['module'], r['truth_group']) == k))
                 for k in set((r['module'], r['truth_group']) for r in formal)), key=str)},
        'user_approved_formal_distribution': {
            'person_face': 468, 'document_text': 217 if False else 218,
            'nature_animals_plants': 332, 'architecture_city_transport': 336,
            'products_food_indoor': 311, 'activity_sports_news_complex': 335},
        'formal_matches_user_approved_distribution': cnt(formal, 'content_class') == {
            'person_face': 468, 'document_text': 218, 'nature_animals_plants': 332,
            'architecture_city_transport': 336, 'products_food_indoor': 311,
            'activity_sports_news_complex': 335},
        'auto_vs_visual_changed_n': len(auto_visual_diff),
        'auto_vs_visual_changed_by_role': dict(collections.Counter(x['role'] for x in auto_visual_diff)),
        'auto_vs_visual_changes_sample': auto_visual_diff[:200],
        'source_disclosure': {
            'original_auto_classification': 'candidate manifest §14.200.2 auto_cv_extra_trees_v1 / dataset metadata labels preserved in auto_content_* columns/truth fields',
            'visual_pre_review_classification': 'resolved2200.csv for existing 2200 (local_visual_pre_review_14200_3); assistant contact-sheet visual review for 33 new raw images (assistant_visual_pre_review_14200_3)',
            'delegated_decisions': '20 decisions from dataset/benchmark2000_local_decisions.zip resolved20.json recorded separately in delegated_decision fields/manifests/decision_application.json',
            'content_adjustment_does_not_change_truth': 'visual content class changes never modify R/G/T/E, overall truth, local truth, masks or sample identity',
        }
    }
    jwrite(OUT / 'manifests/content_classification_report.json', content_rep)
    # ---------------- distribution summary
    dist = {
        'schema': 'distribution_summary_14200_3/1', 'created_at': now(),
        'checks': checks,
        'formal_dataset': cnt(formal, 'dataset'),
        'reserve_dataset': cnt(reserve, 'dataset'),
        'content_truth_formal': {}, 'content_truth_reserve': {},
        'era_bin_formal': cnt(formal, 'era_bin'),
        'era_bin_reserve': cnt(reserve, 'era_bin'),
    }
    for role, arr in (('formal', formal), ('reserve', reserve)):
        d = collections.defaultdict(collections.Counter)
        for r in arr:
            d[r['truth_group']][r['content_class']] += 1
        dist[f'content_truth_{role}'] = {k: dict(v) for k, v in sorted(d.items())}
    jwrite(OUT / 'manifests/distribution_summary.json', dist)
    dist_rows = []
    def add_dist(role, axis, d):
        for k, v in sorted(d.items(), key=lambda x: str(x[0])):
            dist_rows.append({'role': role, 'axis': axis, 'key': k, 'count': v,
                              'ratio_within_role': round(v / (2000 if role == 'formal' else 200), 6)})
    for role, arr in (('formal', formal), ('reserve', reserve)):
        add_dist(role, 'truth', cnt(arr, 'truth_group'))
        add_dist(role, 'module', cnt(arr, 'module'))
        add_dist(role, 'dataset', cnt(arr, 'dataset'))
        add_dist(role, 'content_class_visual', cnt(arr, 'content_class'))
        add_dist(role, 'era_bin', cnt(arr, 'era_bin'))
        add_dist(role, 'module_truth', {f'{k[0]}|{k[1]}': v for k, v in collections.Counter(
            (r['module'], r['truth_group']) for r in arr).items()})
    csv_write(OUT / 'manifests/distribution_summary.csv', dist_rows,
              fields=['role', 'axis', 'key', 'count', 'ratio_within_role'])
    # ---------------- replacement mapping / decision application
    rep_rows = []
    for rep in plan['formal_replacements']:
        s = rep['slot']
        new_sid = rep.get('sample_id')
        if rep['kind'] == 'raw_pool':
            # find new standardized sample id by candidate_id
            nrec = next((r for r in formal if r.get('candidate_id') == rep['candidate_id']), None)
            new_sid = nrec['sample_id'] if nrec else None
        rep_rows.append({
            'role_slot': 'formal', 'slot_old_sample_id': s['sample_id'],
            'slot_old_index': s['old_index'], 'batch': s['batch'], 'order': s['order'],
            'module': s['module'], 'truth_group': s['truth_group'],
            'content_class': s['content_class'], 'old_dataset': s['dataset'],
            'old_source_id': s['source_id'], 'removal_reason': s['reason_kind'],
            'replacement_kind': rep['kind'], 'replacement_candidate_id': rep['candidate_id'],
            'replacement_sample_id': new_sid, 'replacement_dataset': rep['dataset'],
            'replacement_source_id': rep['source_id'],
            'replacement_visual_class': rep['content_class'],
            'replacement_visual_note': rep['visual_note'],
        })
    # reserve mapping rows: retired, promoted, refills
    for sid in sorted(retired_reserve):
        r = rich[sid]
        rep_rows.append({
            'role_slot': 'reserve', 'slot_old_sample_id': sid, 'slot_old_index': '',
            'batch': '', 'order': r.get('order'), 'module': r.get('module'),
            'truth_group': r.get('truth_group'),
            'content_class': resolved[sid]['content_class'],
            'old_dataset': r.get('dataset'), 'old_source_id': r.get('source_id'),
            'removal_reason': 'decision_retire_reserve' if sid in plan['decision_retire_reserve_sids'] else 'extra_columbia_source_tile_dedup',
            'replacement_kind': 'retired_reserve', 'replacement_candidate_id': '',
            'replacement_sample_id': '', 'replacement_dataset': '',
            'replacement_source_id': '', 'replacement_visual_class': '',
            'replacement_visual_note': '',
        })
    for it in refill_assignments:
        vac = it['assigned_vacant_reserve_slot']
        nrec = next(r for r in reserve if r.get('candidate_id') == it['candidate_id'])
        rep_rows.append({
            'role_slot': 'reserve', 'slot_old_sample_id': vac['old_sample_id'],
            'slot_old_index': vac['reserve_order'], 'batch': '',
            'order': vac['reserve_order'], 'module': vac['module'],
            'truth_group': vac['truth_group'], 'content_class': it['content_class'],
            'old_dataset': vac['old_dataset'], 'old_source_id': vac['old_source_id'],
            'removal_reason': vac['why'],
            'replacement_kind': 'reserve_raw_refill',
            'replacement_candidate_id': it['candidate_id'],
            'replacement_sample_id': nrec['sample_id'],
            'replacement_dataset': it['dataset'],
            'replacement_source_id': it['source_id'],
            'replacement_visual_class': it['content_class'],
            'replacement_visual_note': it['visual_note'],
        })
    jwrite(OUT / 'manifests/replacement_mapping.json', {
        'schema': 'replacement_mapping_14200_3/1', 'created_at': now(),
        'formal_replacements_n': len(plan['formal_replacements']),
        'reserve_refills_n': len(refill_assignments),
        'retired_reserve_n': len(retired_reserve),
        'promoted_reserve_n': len(consumed_reserve),
        'rows': rep_rows,
        'note': 'Formal replacements inherit the removed slot batch/order/module/truth; reserve refills inherit vacated reserve_order slots. Replacement dataset/content may differ when same-content/dataset reserve supply insufficient; all formal replacements preserve the removed slot visual content class so the user-approved formal content distribution is unchanged.'})
    csv_write(OUT / 'manifests/replacement_mapping.csv', rep_rows, fields=list(rep_rows[0].keys()))
    # Fill actual new sample ids for raw-pool formal replacements in decision record
    dec_out = copy.deepcopy(dec_app)
    new_by_old = {r['replacement_for_sample_id']: r for r in formal if r.get('replacement_for_sample_id')}
    for sid, dl in dec_out.items():
        if dl.get('action') == 'replace':
            nr = new_by_old.get(sid)
            if nr:
                dl['replacement_sample_id'] = nr['sample_id']
                dl['replacement_candidate_id'] = nr.get('candidate_id')
                dl['replacement_dataset'] = nr.get('dataset')
                dl['replacement_source_id'] = nr.get('source_id')
                dl['replacement_visual_class'] = nr.get('content_class')
    jwrite(OUT / 'manifests/decision_application.json', {
        'schema': 'decision_application_14200_3/1', 'created_at': now(),
        'source_package': 'dataset/benchmark2000_local_decisions.zip::resolved20.json',
        'decision_count': len(dec_out), 'decisions': dec_out,
        'preferred_overridden_by_extra_dedup': plan['decision_preferred_overridden_by_extra_dedup'],
        'extra_columbia_formal_remove': plan['extra_formal_remove'],
        'extra_columbia_reserve_retire': plan['extra_reserve_retire'],
        'note': '16 formal replace decisions applied; 3 IMD2020 samples kept with localization ambiguity observation subset; 1 reserve retired & refilled; additional Columbia exact auth-tile duplicates removed and replaced/retired with mapping recorded.'})
    # ---------------- review_status (provisional; stage4 updates near flags if any)
    def review_entry(role, rec):
        return {
            'sample_id': rec['sample_id'], 'role': role,
            'candidate_id': rec.get('candidate_id'), 'dataset': rec.get('dataset'),
            'module': rec.get('module'), 'truth_group': rec.get('truth_group'),
            'auto_check_status': rec.get('auto_check_status'),
            'auto_check_passed': rec.get('auto_check_passed'),
            'auto_check_serious_reasons': rec.get('auto_check_serious_reasons', []),
            'auto_informational_flags': rec.get('auto_informational_flags', []),
            'needs_human_decision': rec.get('needs_human_decision'),
            'decision_reasons': rec.get('decision_reasons', []),
            'near_duplicate_suspected': rec.get('near_duplicate_suspected', False),
            'near_duplicate_matches': rec.get('near_duplicate_matches', []),
            'content_class': rec.get('content_class'),
            'content_source': rec.get('content_source'),
            'content_confidence': rec.get('content_confidence'),
            'auto_content_class': rec.get('auto_content_class'),
            'visual_pre_review_changed': rec.get('visual_pre_review_changed'),
            'visual_pre_review_status': rec.get('visual_pre_review_status'),
            'delegated_decision': rec.get('delegated_decision'),
            'replacement_type': rec.get('replacement_type'),
            'replacement_for_sample_id': rec.get('replacement_for_sample_id'),
            'mask_kind': rec.get('mask_kind'), 'mask_quality': rec.get('mask_quality'),
            'mask_area_ratio': rec.get('mask_area_ratio'),
            'reference_available': bool((rec.get('reference_qa') or {}).get('ref_available')),
        }
    rev = {'formal': {r['sample_id']: review_entry('formal', r) for r in formal},
           'reserve': {r['sample_id']: review_entry('reserve', r) for r in reserve}}
    def rev_summary(d):
        return {
            'auto_status_counts': dict(collections.Counter(v['auto_check_status'] for v in d.values())),
            'needs_human': sum(1 for v in d.values() if v['needs_human_decision']),
            'reason_counts': dict(collections.Counter(r for v in d.values() for r in v['decision_reasons'])),
            'visual_pre_review_status_counts': dict(collections.Counter(v['visual_pre_review_status'] for v in d.values())),
            'changed_in_14200_3': sum(1 for v in d.values() if v.get('replacement_type') is not None and v.get('replacement_type') not in (None, '')),
        }
    jwrite(OUT / 'manifests/review_status.json', {
        'schema': 'review_status_14200_3/1', 'created_at': now(),
        'rules': {
            'visual_pre_review': 'All 2200 items have local visual pre-review classification (existing 2200 from resolved2200.csv; 33 new raw images assistant visual pre-review). Original auto classification preserved in auto_content_* fields.',
            'auto_check_separate_from_human': 'auto_check_status/auto_check_passed are automatic; visual_pre_review/decision provenance are separate fields; human decisions from local package are recorded in delegated_decision.',
            'needs_human_decision_reasons': ['near_duplicate_suspected', 'mask_large_or_full_region_ge80pct',
                                             'image_very_dark', 'image_very_bright_non_document',
                                             'missing_mask'],
            'content_auto_low_confidence': 'original auto low confidence is informational only; all content classes are now local/assistant visual pre-review classes',
        },
        'summary': {'formal': rev_summary(rev['formal']), 'reserve': rev_summary(rev['reserve'])},
        'formal': rev['formal'], 'reserve': rev['reserve'],
    })
    # save stage3 summary
    summary = {'schema': 'stage3_assemble_summary_14200_3/1', 'created_at': t0,
               'finished_at': now(), 'checks': checks,
               'batches_ok': True, 'batch0_truth_examples': [b['truth'] for b in batches[:4]],
               'out': str(OUT)}
    jwrite(ANA / 'stage3_assemble_summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
