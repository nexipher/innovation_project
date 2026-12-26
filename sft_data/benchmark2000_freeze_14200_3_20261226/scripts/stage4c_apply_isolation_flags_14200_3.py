#!/usr/bin/env python3
"""Apply final isolation near-duplicate screen results into truth/manifests/review
status (keeps all other stage3 fields intact)."""
from __future__ import annotations
import collections, csv, json
from datetime import datetime
from pathlib import Path
ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'dataset/benchmark2000_v1'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
def now(): return datetime.now().astimezone().isoformat(timespec='seconds')
def jload(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def jwrite(p, obj): Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
def csv_write(p, rows, fields):
    with open(p, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
def main():
    iso = jload(OUT / 'manifests/isolation_report.json')
    unmatched = iso['selected_vs_history_near_duplicates']['unexpected_rows_sample']
    within = iso['within_selected_near_duplicates']['pairs_sample']
    hist_by_sid = collections.defaultdict(list)
    seen = set()
    for r in unmatched:
        key = (r['sample_id'], r['hist_source_id'], r['hist_group'])
        if key in seen: continue
        seen.add(key)
        hist_by_sid[r['sample_id']].append({
            'kind': 'history', 'hist_group': r['hist_group'],
            'hist_dataset': r['hist_dataset'], 'hist_source_id': r['hist_source_id'],
            'hist_path': r['hist_path_or_desc'],
            'dhash': r['dhash'], 'ahash': r['ahash'], 'phash': r['phash'],
            'aspect_logdiff': r['aspect_logdiff'],
            'note': 'AIForge XFUND template/field layout similarity vs historical reference; different form source/page_group (pHash high); manual review only; not an exact duplicate.'})
    near_by_sid = collections.defaultdict(list)
    for sid, arr in hist_by_sid.items(): near_by_sid[sid].extend(arr)
    for p in within:
        for a, b in ((p['a_sample_id'], p['b_sample_id']), (p['b_sample_id'], p['a_sample_id'])):
            near_by_sid[a].append({
                'kind': 'within_selected', 'other_sample_id': b,
                'other_candidate': p['b_candidate'] if a == p['a_sample_id'] else p['a_candidate'],
                'dhash': p['dhash'], 'ahash': p['ahash'], 'phash': p['phash'],
                'aspect_logdiff': p['aspect_logdiff'],
                'note': 'Suspected visual near-duplicate by dHash/aHash threshold; manual review only.'})
    def patch(rec, role):
        sid = rec['sample_id']
        nm = near_by_sid.get(sid, [])
        rec['near_duplicate_suspected'] = bool(nm)
        rec['near_duplicate_matches'] = nm
        reasons = list(rec.get('decision_reasons') or [])
        if nm and 'near_duplicate_suspected' not in reasons:
            reasons.append('near_duplicate_suspected')
        rec['decision_reasons'] = reasons
        serious = bool(reasons)
        rec['needs_human_decision'] = serious
        rec['auto_check_passed'] = not serious
        rec['auto_check_status'] = ('needs_human' if serious else
                                    ('pass_with_notes' if rec.get('auto_informational_flags') else 'pass'))
        rec['auto_check_serious_reasons'] = reasons
        return rec
    for role, tf, mf_csv, mf_json in [
        ('formal', OUT/'truth.json', OUT/'manifests/candidate_manifest.csv', OUT/'manifests/candidate_manifest.json'),
        ('reserve', OUT/'reserve/truth.json', OUT/'manifests/reserve_manifest.csv', OUT/'manifests/reserve_manifest.json')]:
        truth = jload(tf)
        truth = [patch(r, role) for r in truth]
        jwrite(tf, truth)
        man = jload(mf_json)
        by_sid = {r['sample_id']: r for r in truth}
        for m in man:
            t = by_sid[m['sample_id']]
            for k in ('near_duplicate_suspected', 'auto_check_status', 'auto_check_passed',
                      'needs_human_decision', 'decision_reasons'):
                m[k] = t[k]
        jwrite(mf_json, man)
        if mf_csv.exists():
            rows = list(csv.DictReader(open(mf_csv, encoding='utf-8-sig')))
            fields = list(rows[0].keys())
            for rr in rows:
                t = by_sid[rr['sample_id']]
                rr['near_duplicate_suspected'] = t['near_duplicate_suspected']
                rr['auto_check_status'] = t['auto_check_status']
                rr['auto_check_passed'] = t['auto_check_passed']
                rr['needs_human_decision'] = t['needs_human_decision']
                rr['decision_reasons'] = json.dumps(t['decision_reasons'], ensure_ascii=False)
            csv_write(mf_csv, rows, fields)
    # review_status update
    rs = jload(OUT/'manifests/review_status.json')
    for role in ('formal', 'reserve'):
        truth = {r['sample_id']: r for r in jload(OUT/'truth.json' if role=='formal' else OUT/'reserve/truth.json')}
        for sid, e in rs[role].items():
            t = truth[sid]
            for k in ('near_duplicate_suspected', 'near_duplicate_matches', 'auto_check_status',
                      'auto_check_passed', 'auto_check_serious_reasons', 'needs_human_decision',
                      'decision_reasons', 'auto_informational_flags'):
                e[k] = t.get(k)
        vals = list(rs[role].values())
        rs['summary'][role] = {
            'auto_status_counts': dict(collections.Counter(v['auto_check_status'] for v in vals)),
            'needs_human': sum(1 for v in vals if v['needs_human_decision']),
            'reason_counts': dict(collections.Counter(r for v in vals for r in v['decision_reasons'])),
            'visual_pre_review_status_counts': dict(collections.Counter(v['visual_pre_review_status'] for v in vals)),
            'changed_in_14200_3': sum(1 for v in vals if v.get('replacement_type') not in (None, '')),
        }
    rs['created_at'] = now()
    jwrite(OUT/'manifests/review_status.json', rs)
    print(json.dumps({'flagged_sample_ids': sorted(near_by_sid), 'n_flagged': len(near_by_sid),
                      'summary_formal': rs['summary']['formal'], 'summary_reserve': rs['summary']['reserve']},
                     ensure_ascii=False, indent=1))
if __name__ == '__main__':
    main()
