#!/usr/bin/env python3
"""§14.200.3 Columbia component-level provenance audit.

Maps each of the 180 4cam_splc images to the exact authentic source tile used
for its camera-1 background (direct pixel match in the edgemask red region) and
its camera-2 pasted region (SIFT+RANSAC homography to authentic tiles).
This addresses the §14.200.2 residual risk that Columbia base/donor tile reuse
was not audited at component level. Read-only on raw data; no model inference.
"""
from __future__ import annotations
import collections, json, re, time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np

ROOT = Path('/root/autodl-tmp/innovation_project')
RAW = ROOT / 'dataset/Columbia/raw'
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
AUTH = RAW / '4cam_auth'
SPLC = RAW / '4cam_splc'
EM_SPLC = SPLC / 'edgemask'

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def sift_feats(img, nfeatures=900):
    sift = cv2.SIFT_create(nfeatures=nfeatures, contrastThreshold=0.02)
    kp, des = sift.detectAndCompute(img, None)
    return kp, des

_AUTH_FEATS = None
def init_worker():
    global _AUTH_FEATS
    if _AUTH_FEATS is not None:
        return
    af = {}
    for f in sorted(AUTH.glob('*.tif')):
        im = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
        kp, des = sift_feats(im)
        if des is not None and len(kp) >= 4:
            af[f.stem] = (kp, des, im.shape)
    _AUTH_FEATS = af
    cv2.setNumThreads(1)

def match_patch_one(args):
    name, cam1, cam2 = args
    global _AUTH_FEATS
    if _AUTH_FEATS is None:
        init_worker()
    stem = Path(name).stem
    im = cv2.imread(str(SPLC / name), cv2.IMREAD_GRAYSCALE)
    kp, des = sift_feats(im)
    if des is None:
        return stem, []
    bf = cv2.BFMatcher(cv2.NORM_L2)
    scores = []
    for an, (ak, ad, ashape) in _AUTH_FEATS.items():
        if not (an.startswith(cam1 + '_') or an.startswith(cam2 + '_')):
            continue
        res = bf.knnMatch(des, ad, k=2)
        good = [p[0] for p in res if len(p) == 2 and p[0].distance < 0.72 * p[1].distance]
        if len(good) < 10:
            continue
        src = np.float32([kp[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([ak[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        H, mk = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        inl = int(mk.sum()) if mk is not None else 0
        if inl >= 15:
            scores.append((inl, an, len(good)))
    scores.sort(reverse=True)
    return stem, scores[:5]

def main():
    WORK.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    # --- direct background source: red edgemask pixels compare with same-camera auth tiles
    auth_by_cam = collections.defaultdict(list)
    for f in sorted(AUTH.glob('*.tif')):
        cam = f.stem.split('_')[0]
        auth_by_cam[cam].append((f.stem, cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)))
    bg_map = {}
    for f in sorted(SPLC.glob('*.tif')):
        stem = f.stem
        cam1 = stem.split('_')[0]
        im = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
        em_path = EM_SPLC / f'{stem}_edgemask.jpg'
        if not em_path.exists():
            em_path = EM_SPLC / f'{stem}_edgemask_3.jpg'
        em = cv2.imread(str(em_path))
        if em is None:
            bg_map[stem] = {'source_stem': None, 'error': 'missing_edgemask'}
            continue
        if em.shape[:2] != im.shape[:2]:
            em = cv2.resize(em, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
        red = (em[:, :, 2].astype(int) > em[:, :, 1].astype(int)) & (em.sum(axis=2) > 30)
        if red.sum() == 0:
            bg_map[stem] = {'source_stem': None, 'error': 'empty_red_region'}
            continue
        cands = []
        for an, aim in auth_by_cam[cam1]:
            if aim.shape != im.shape:
                # compare after same-dim check only; record mismatch count separately
                continue
            d = np.abs(im.astype(np.int16) - aim.astype(np.int16))
            cands.append((float(np.median(d[red])), float(d[red].mean()), an))
        cands.sort()
        if not cands:
            bg_map[stem] = {'source_stem': None, 'error': 'no_same_shape_auth_candidate'}
            continue
        best = cands[0]
        second = cands[1] if len(cands) > 1 else None
        bg_map[stem] = {
            'source_stem': best[2], 'median_abs_diff': round(best[0], 4),
            'mean_abs_diff': round(best[1], 4),
            'second_best_stem': second[2] if second else None,
            'second_best_median_abs_diff': round(second[0], 4) if second else None,
            'red_pixel_fraction': round(float(red.mean()), 4),
            'method': 'direct_pixel_diff_on_edgemask_camera1_region',
        }
    # --- patch source: SIFT+RANSAC against expected camera1/camera2 auth tiles
    tasks = []
    for f in sorted(SPLC.glob('*.tif')):
        m = re.match(r'([a-z0-9]+)_([a-z0-9]+)_sub_(\d+)\.tif$', f.name)
        tasks.append((f.name, m.group(1), m.group(2)))
    with Pool(8, initializer=init_worker) as pool:
        patch_res = dict(pool.imap_unordered(match_patch_one, tasks))
    out = {
        'schema': 'columbia_source_map_14200_3/1',
        'created_at': now(),
        'note': ('Background (camera1) source is identified by direct pixel identity '
                 '(median abs diff on red edgemask region) against the 183 auth tiles. '
                 'Patch (camera2) source is identified by SIFT+RANSAC inliers against '
                 'expected-camera auth tiles (top5 retained); some low-texture patches '
                 'may remain unmatched and are recorded as null.'),
        'n_auth_tiles': len(list(AUTH.glob('*.tif'))),
        'n_splc': len(list(SPLC.glob('*.tif'))),
        'splc_map': {},
    }
    for f in sorted(SPLC.glob('*.tif')):
        stem = f.stem
        cam1, cam2 = stem.split('_')[0], stem.split('_')[1]
        ms = patch_res.get(stem, [])
        t1 = [x for x in ms if x[1].startswith(cam1 + '_')]
        t2 = [x for x in ms if x[1].startswith(cam2 + '_')]
        out['splc_map'][stem] = {
            'source_id': stem,
            'cam1_expected': cam1, 'cam2_expected': cam2,
            'cam1_background': bg_map.get(stem, {}),
            'cam2_patch': {
                'top_matches': [{'source_stem': x[1], 'inliers': x[0], 'good_matches': x[2]} for x in ms],
                'best_cam1': ({'source_stem': t1[0][1], 'inliers': t1[0][0]} if t1 else None),
                'best_cam2': ({'source_stem': t2[0][1], 'inliers': t2[0][0]} if t2 else None),
                'method': 'SIFT_RANSAC_homography_inliers',
            },
        }
    bg_ok = sum(1 for v in out['splc_map'].values()
                if v['cam1_background'].get('source_stem') and v['cam1_background'].get('median_abs_diff', 9) <= 2.0)
    p_ok = sum(1 for v in out['splc_map'].values() if v['cam2_patch'].get('best_cam2'))
    out['summary'] = {
        'background_exact_median_le2_n': bg_ok,
        'background_missing_n': sum(1 for v in out['splc_map'].values()
                                    if not v['cam1_background'].get('source_stem')),
        'patch_best_cam2_mapped_n': p_ok,
        'patch_missing_n': sum(1 for v in out['splc_map'].values()
                               if not v['cam2_patch'].get('best_cam2')),
        'elapsed_s': round(time.time() - t0, 1),
    }
    (WORK / 'columbia_splc_source_map_full_14200_3.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(out['summary'], ensure_ascii=False))
    # console sanity for selected notes
    for stem in ['canong3_kodakdcs330_sub_26', 'canong3_nikond70_sub_06',
                 'canong3_nikond70_sub_30', 'canong3_canonxt_sub_22',
                 'canong3_nikond70_sub_08', 'canong3_kodakdcs330_sub_27']:
        v = out['splc_map'][stem]
        print(stem, 'bg=', v['cam1_background'].get('source_stem'),
              v['cam1_background'].get('median_abs_diff'),
              'patch=', (v['cam2_patch'].get('best_cam2') or {}).get('source_stem'),
              (v['cam2_patch'].get('best_cam2') or {}).get('inliers'))

if __name__ == '__main__':
    main()
