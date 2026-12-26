#!/usr/bin/env python3
"""§14.200.3 Stage 0: verify local visual decision package against §14.200.2
candidate manifest/truth, normalize resolved2200 classifications and delegated
decisions. Read-only; no dataset modified here."""
from __future__ import annotations
import collections, csv, hashlib, io, json, sys, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
CAND = ROOT / 'dataset/benchmark2000_v1_candidate'
ZIP_PATH = ROOT / 'dataset/benchmark2000_local_decisions.zip'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
ANA = EXP / 'analysis'
WORK.mkdir(parents=True, exist_ok=True)
ANA.mkdir(parents=True, exist_ok=True)
TARGET_FORMAL = {'person_face': 468, 'document_text': 218, 'nature_animals_plants': 332,
                 'architecture_city_transport': 336, 'products_food_indoor': 311,
                 'activity_sports_news_complex': 335}
CONTENT_LABELS = {
    'person_face': '人物、人脸',
    'document_text': '文档、票据、海报、场景文字',
    'nature_animals_plants': '风景、动物、植物',
    'architecture_city_transport': '建筑、城市、交通',
    'products_food_indoor': '商品、食物、室内物品',
    'activity_sports_news_complex': '活动、体育、新闻、复杂合成'}

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    rep = {'schema': 'decision_package_validation_14200_3/1', 'created_at': now(),
           'zip_path': str(ZIP_PATH), 'zip_sha256': sha_file(ZIP_PATH)}
    z = zipfile.ZipFile(ZIP_PATH)
    rep['zip_members'] = z.namelist()
    rep['zip_crc_bad_member'] = z.testzip()
    assert rep['zip_crc_bad_member'] is None, rep['zip_crc_bad_member']
    resolved20 = json.loads(z.read('resolved20.json'))
    resolved2200_rows = list(csv.DictReader(io.StringIO(z.read('resolved2200.csv').decode('utf-8-sig'))))
    resolved20_csv_rows = list(csv.DictReader(io.StringIO(z.read('resolved20.csv').decode('utf-8-sig'))))
    assert resolved20['schema'] == 'benchmark2000_delegated_review/1'
    assert resolved20['selection'] == '64d587d7'
    assert resolved20['applied_to_dataset'] is False
    decisions = resolved20['decisions']
    assert len(decisions) == 20 and len(resolved20_csv_rows) == 20
    # manifest hashes
    cand_csv_sha = sha_file(CAND / 'manifests/candidate_manifest.csv')
    res_csv_sha = sha_file(CAND / 'manifests/reserve_manifest.csv')
    assert resolved20['manifest_sha256']['candidate'] == cand_csv_sha
    assert resolved20['manifest_sha256']['reserve'] == res_csv_sha
    rep['manifest_sha256'] = {'candidate': cand_csv_sha, 'reserve': res_csv_sha,
                              'matches_resolved20': True}
    cand_rows = list(csv.DictReader(open(CAND / 'manifests/candidate_manifest.csv', encoding='utf-8-sig')))
    res_rows = list(csv.DictReader(open(CAND / 'manifests/reserve_manifest.csv', encoding='utf-8-sig')))
    by_sid = {r['sample_id']: r for r in cand_rows + res_rows}
    assert len(by_sid) == 2200
    truth = json.load(open(CAND / 'truth.json'))
    rtruth = json.load(open(CAND / 'reserve/truth.json'))
    assert len(truth) == 2000 and len(rtruth) == 200
    assert sum(1 for r in resolved2200_rows if r['role'] == 'formal') == 2000
    assert sum(1 for r in resolved2200_rows if r['role'] == 'reserve') == 200
    # resolved2200 basic validation
    seen = set()
    rmap = {}
    for r in resolved2200_rows:
        sid = r['sample_id']
        assert sid in by_sid and sid not in seen
        seen.add(sid)
        m = by_sid[sid]
        assert r['role'] == m['role'] and r['truth'] == m['truth_group'] and r['dataset'] == m['dataset']
        assert r['content_class'] in TARGET_FORMAL
        assert r['content_label'] == CONTENT_LABELS[r['content_class']]
        rmap[sid] = r
    assert len(seen) == 2200
    rep['resolved2200_rows'] = len(resolved2200_rows)
    rep['all_sample_ids_match_manifest_truth'] = True
    # compare original auto classification with candidate manifest
    auto_mismatch = []
    for sid, r in rmap.items():
        if r['original_class'] != by_sid[sid]['content_class']:
            auto_mismatch.append({'sample_id': sid,
                                  'resolved_original': r['original_class'],
                                  'manifest_content_class': by_sid[sid]['content_class']})
    rep['original_class_vs_candidate_manifest_mismatch_n'] = len(auto_mismatch)
    rep['original_class_vs_candidate_manifest_mismatch_sample'] = auto_mismatch[:10]
    # distributions / actions / changed / review
    formal_classes = collections.Counter(r['content_class'] for r in resolved2200_rows if r['role'] == 'formal')
    reserve_classes = collections.Counter(r['content_class'] for r in resolved2200_rows if r['role'] == 'reserve')
    rep['formal_visual_content_distribution'] = dict(formal_classes)
    rep['reserve_visual_content_distribution'] = dict(reserve_classes)
    assert dict(formal_classes) == TARGET_FORMAL, dict(formal_classes)
    rep['formal_distribution_matches_user_approved'] = True
    rep['actions'] = dict(collections.Counter(r['action'] for r in resolved2200_rows))
    rep['changed_counts'] = {f'{k[0]}:{k[1]}': v for k, v in collections.Counter((r['role'], r['changed']) for r in resolved2200_rows).items()}
    rep['review_counts'] = {f'{k[0]}:{k[1]}': v for k, v in collections.Counter((r['role'], r['review']) for r in resolved2200_rows).items()}
    assert rep['actions'] == {'retain_candidate': 2180, 'replace': 16,
                              'keep_separate_localization': 3, 'retire_reserve': 1}
    # decisions validation
    dec_out = {}
    for sid, d in decisions.items():
        assert d['sample_id'] == sid and sid in by_sid
        m = by_sid[sid]
        assert d['dataset'] == m['dataset'] and d['truth'] == m['truth_group'] and d['role'] == m['role']
        assert d['module'] == m['module']
        # decision sha256 = candidate standardized image file sha (and/or final image sha)
        row = by_sid[sid]
        file_sha = sha_file(CAND / row['image'])
        assert d['sha256'] == file_sha, (sid, d['sha256'], file_sha)
        assert d['index'] == int(rmap[sid]['index'])
        if d.get('preferred_sample_id'):
            p = by_sid[d['preferred_sample_id']]
            assert d['preferred_index'] == int(rmap[d['preferred_sample_id']]['index'])
            assert p['role'] == 'formal'
        dec_out[sid] = {
            'sample_id': sid, 'index': d['index'], 'role': d['role'],
            'dataset': d['dataset'], 'module': d['module'], 'truth': d['truth'],
            'sha256': d['sha256'], 'group': d['group'], 'action': d['action'],
            'label': d['label'], 'reason': d['reason'],
            'preferred_index': d.get('preferred_index'),
            'preferred_sample_id': d.get('preferred_sample_id') or '',
            'origin': d['origin'],
        }
    rep['decision_count'] = len(dec_out)
    rep['decision_sha256_all_match_candidate_files'] = True
    # csv vs json consistency
    for cr in resolved20_csv_rows:
        sid = cr['sample_id']
        assert sid in dec_out
        assert cr['action'] == dec_out[sid]['action']
        assert cr['dataset'] == dec_out[sid]['dataset']
    rep['resolved20_csv_matches_json'] = True
    rep['instructions'] = resolved20.get('instructions', [])
    # save normalized work products
    (WORK / 'resolved2200_normalized_14200_3.json').write_text(
        json.dumps({'schema': 'resolved2200_normalized/1', 'created_at': now(),
                    'rows': {sid: r for sid, r in rmap.items()},
                    'row_order': [r['sample_id'] for r in resolved2200_rows]},
                   ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (WORK / 'resolved20_normalized_14200_3.json').write_text(
        json.dumps({'schema': 'resolved20_normalized/1', 'created_at': now(),
                    'decisions': dec_out}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (ANA / 'decision_package_validation.json').write_text(
        json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: rep[k] for k in ['zip_crc_bad_member', 'manifest_sha256',
                                          'resolved2200_rows', 'actions',
                                          'original_class_vs_candidate_manifest_mismatch_n',
                                          'formal_visual_content_distribution',
                                          'decision_count',
                                          'decision_sha256_all_match_candidate_files']},
                     ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
