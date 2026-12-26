#!/usr/bin/env python3
"""Build lightweight dataset inventory preview (local assets + ZIP; not official sampling)."""
from __future__ import annotations

import csv
import io
import json
import lmdb
import os
import tarfile
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image, ImageDraw

ROOT = Path("/root/autodl-tmp/innovation_project")
DS = ROOT / "dataset"
EXP = ROOT / "sft_data/benchmark2000_inventory_14200_1_20261226"
PREV = EXP / "preview"
ASSETS = PREV / "assets"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")
THUMB = 280


def J(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def load_img_bytes(b):
    im = Image.open(io.BytesIO(b))
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def load_img_path(p):
    return load_img_bytes(Path(p).read_bytes())


def mask_hot(mask_bytes_or_arr, rgb):
    if isinstance(mask_bytes_or_arr, (bytes, bytearray)):
        arr = np.array(Image.open(io.BytesIO(mask_bytes_or_arr)).convert("L"))
    else:
        arr = mask_bytes_or_arr
    if arr.ndim == 3:
        arr = arr[..., 0]
    mask = Image.fromarray((arr > 0).astype(np.uint8) * 255)
    if mask.size != rgb.size:
        mask = mask.resize(rgb.size, Image.Resampling.NEAREST)
    base = np.array(rgb.convert("RGB")).astype(np.float32)
    m = np.array(mask) > 0
    out = base.copy()
    out[m] = out[m] * 0.45 + np.array([255, 60, 40]) * 0.55
    return Image.fromarray(out.astype(np.uint8))


def save_thumb(im, rel):
    p = ASSETS / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    im = im.convert("RGB")
    im.thumbnail((THUMB, THUMB), Image.Resampling.LANCZOS)
    im.save(p, "JPEG", quality=80, optimize=True)
    return str(p.relative_to(PREV))


def tar_bytes(tar_path, member):
    with tarfile.open(tar_path) as tf:
        m = tf.getmember(member)
        return tf.extractfile(m).read()


def zip_bytes(zp, member):
    with zipfile.ZipFile(zp) as z:
        return z.read(member)


def zip_names(zp, exts=None):
    with zipfile.ZipFile(zp) as z:
        fs = [n for n in z.namelist() if not n.endswith("/")]
    if exts:
        fs = [n for n in fs if os.path.splitext(n)[1].lower() in exts]
    return fs


def card(did, title, badges, summary, samples, notes=""):
    return {"dataset_id": did, "title": title, "badges": badges,
            "summary": summary, "samples": samples, "notes": notes}


def sample_row(label, images, caption=""):
    # images: list of (role, rel_path)
    return {"label": label, "images": [{"role": r, "path": p} for r, p in images],
            "caption": caption}


def build():
    cards = []
    # 1 GenImage
    real_files = sorted(f for f in os.listdir(DS / "Real") if f.endswith(".jpg"))
    adm = sorted(f for f in os.listdir(DS / "GenImage_q95/ADM") if f.endswith(".jpg"))
    mj = sorted(f for f in os.listdir(DS / "GenImage_q95/Midjourney") if f.endswith(".jpg"))
    samples = []
    for lab, p in [("ADM fake (G)", DS / "GenImage_q95/ADM" / adm[0]),
                   ("Midjourney fake (G)", DS / "GenImage_q95/Midjourney" / mj[0]),
                   ("Real pool (R)", DS / "Real" / real_files[0])]:
        samples.append(sample_row(lab, [(lab, save_thumb(load_img_path(p), f"GenImage/{len(samples)}_{Path(p).stem}.jpg"))]))
    cards.append(card("GenImage", "GenImage + Real (shared pool)",
                      ["ready", "G/R", "no mask"],
                      "8000 fake (8 generators ×1000) + 1000 shared Real; q95 derivatives same sources; strict isolated after direct+SFT train: 47 (28G/19R).",
                      samples,
                      "Raw: GenImage_Test PNG + Real JPG; q95 copies derived duplicates."))

    # 2 Synthbuster
    sb_fake = zip_names(DS / "Synthbuster/synthbuster_candidates.zip", {".png", ".jpg", ".jpeg"})
    sb_real = zip_names(DS / "Synthbuster/real_RAISE_1k.zip", {".png"})
    samples = []
    for lab, n, zp in [("Synthbuster fake (G)", sb_fake[0], DS / "Synthbuster/synthbuster_candidates.zip"),
                       ("RAISE real (R)", sb_real[0], DS / "Synthbuster/real_RAISE_1k.zip"),
                       ("Synthbuster fake (G) 2", sb_fake[20], DS / "Synthbuster/synthbuster_candidates.zip")]:
        im = load_img_bytes(zip_bytes(zp, n))
        samples.append(sample_row(lab, [(lab, save_thumb(im, f"Synthbuster/{len(samples)}_{os.path.basename(n)}.jpg"))]))
    cards.append(card("Synthbuster", "Synthbuster + real_RAISE_1k",
                      ["zip not extracted", "G/R", "no mask"],
                      "63 fake across 9 generators (7 each), 1000 real RAISE-1k; 63 fake paired to real stems; 12 RAISE stems overlap Korus pristine.",
                      samples, "Real_RAISE_1k SHA verified; candidates central dir readable."))

    # 3 Chameleon
    ch = zip_names(DS / "Chameleon/Chameleon.zip", {".jpg", ".jpeg", ".png"})
    ch_r = [n for n in ch if "/0_real/" in n][:2]
    ch_f = [n for n in ch if "/1_fake/" in n][:2]
    samples = []
    for lab, n in [("Chameleon real (R)", ch_r[0]), ("Chameleon fake (G)", ch_f[0]),
                   ("Chameleon real 2 (R)", ch_r[1]), ("Chameleon fake 2 (G)", ch_f[1])]:
        im = load_img_bytes(zip_bytes(DS / "Chameleon/Chameleon.zip", n))
        samples.append(sample_row(lab, [(lab, save_thumb(im, f"Chameleon/{len(samples)}_{os.path.basename(n)}.jpg"))]))
    cards.append(card("Chameleon", "Chameleon (test: 0_real / 1_fake)",
                      ["zip not extracted", "R 14863 / G 11170", "no mask"],
                      "26,033 JPG test-only; real vs AI generated; no content labels.", samples,
                      "Preview randomly first entries; not formal sampling."))

    # 4 WildRF
    wr = zip_names(DS / "WildRF/WildRF.zip", {".jpg", ".jpeg", ".jfif", ".png"})
    picks = []
    for plat, lab in [("facebook/0_real", "WildRF facebook real"),
                      ("reddit/1_fake", "WildRF reddit fake"),
                      ("twitter/1_fake", "WildRF twitter fake")]:
        cand = [n for n in wr if n.startswith(f"WildRF/test/{plat}/")]
        if cand:
            picks.append((lab, cand[0]))
    samples = []
    for lab, n in picks:
        im = load_img_bytes(zip_bytes(DS / "WildRF/WildRF.zip", n))
        samples.append(sample_row(lab, [(lab, save_thumb(im, f"WildRF/{len(samples)}_{os.path.basename(n)}.jpg"))]))
    cards.append(card("WildRF", "WildRF (in-the-wild social media)",
                      ["full+test_only zip", "R 2806 / G 2807", "no mask"],
                      "5613 unique images; train/val/test; test platform facebook/reddit/twitter; test_only zip exact duplicate subset.",
                      samples, "Native social compression retained; full zip used for count; test_only duplicate ignored."))

    # 5 AIGI-Bench
    samples = []
    for fn, gen in [("aigibench_GLIDE.zip", "GLIDE"), ("aigibench_FLUX1-dev.zip", "FLUX1-dev"),
                    ("aigibench_DALLE-3.zip", "DALLE-3"), ("aigibench_Midjourney.zip", "Midjourney")]:
        zp = DS / "AIGI-Bench" / fn
        fs = zip_names(zp, {".jpg", ".jpeg", ".png"})
        r = next((n for n in fs if "/0_real/" in n), None)
        f = next((n for n in fs if "/1_fake/" in n), None)
        imgs = []
        if r:
            imgs.append(("real", save_thumb(load_img_bytes(zip_bytes(zp, r)), f"AIGI/{gen}_real.jpg")))
        if f:
            imgs.append(("fake", save_thumb(load_img_bytes(zip_bytes(zp, f)), f"AIGI/{gen}_fake.jpg")))
        samples.append(sample_row(f"{gen} local 14R+14F", imgs))
    cards.append(card("AIGI-Bench", "AIGI-Bench local 4 zips",
                      ["zip not extracted", "56R + 56G", "4 generators"],
                      "Local subset: GLIDE/FLUX1-dev/DALLE-3/Midjourney, 14 real +14 fake each; enough for 40R+40G (tight on G).",
                      samples, "SOURCE.json per-file hashes inside each zip."))

    # 6 AutoSplice
    as_base = "39406"
    im_auth = load_img_path(DS / f"AutoSplice/Authentic/{as_base}.jpg")
    im_forged = load_img_path(DS / f"AutoSplice/Forged_JPEG100/{as_base}_0.jpg")
    mbytes = (DS / f"AutoSplice/Mask/{as_base}_mask.png").read_bytes()
    samples = [sample_row("AutoSplice base 39406", [
        ("authentic R", save_thumb(im_auth, "AutoSplice/auth.jpg")),
        ("forged T", save_thumb(im_forged, "AutoSplice/forged.jpg")),
        ("mask", save_thumb(Image.open(io.BytesIO(mbytes)).convert("RGB"), "AutoSplice/mask.jpg")),
        ("overlay", save_thumb(mask_hot(mbytes, im_forged), "AutoSplice/overlay.jpg")),
    ], "T base; 1-3 forged variants share mask; q95 derivative same sources")]
    cards.append(card("AutoSplice", "AutoSplice (Visual News + DALL-E2 text-prompt local edit)",
                      ["extracted", "R 2273 / T 1710 bases", "pixel mask"],
                      "5894 images: 2273 authentic +3621 forged variants (1710 bases x1-3); 1710 masks; JPEG75/90/100 duplicates of variants.",
                      samples,
                      "Strict rem after direct+SFT train=193 bases (146 forged); all base sources in historical SFT candidate/dev pools."))

    # 7 COVERAGE
    c_orig = load_img_path(DS / "COVERAGE/image/1.tif")
    c_tamp = load_img_path(DS / "COVERAGE/image/1t.tif")
    cm = load_img_path(DS / "COVERAGE/mask/1forged.tif")
    samples = [sample_row("COVERAGE pair 1", [
        ("original R", save_thumb(c_orig, "COVERAGE/orig.jpg")),
        ("tampered T", save_thumb(c_tamp, "COVERAGE/tampered.jpg")),
        ("forged mask", save_thumb(cm, "COVERAGE/mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(cm.convert("L")), c_tamp), "COVERAGE/overlay.jpg")),
    ], "Each pair has 3 masks: copy/paste/forged; 100 pairs; 70 isolated bases")]
    cards.append(card("COVERAGE", "COVERAGE (copy-move; ICIP 2016)",
                      ["extracted", "100R +100T", "3 pixel masks/pair"],
                      "100 pairs TIFF +300 masks +4 MAT; rotation/scaling/translation/illumination/free-form/combination.",
                      samples, "Remaining after historical used30 bases: 70."))

    # 8 Columbia
    co_auth = load_img_path(DS / "Columbia/raw/4cam_auth/canong3_02_sub_01.tif")
    co_tamp = load_img_path(DS / "Columbia/raw/4cam_splc/canong3_canonxt_sub_01.tif")
    em_path = DS / "Columbia/raw/4cam_splc/edgemask/canong3_canonxt_sub_01_edgemask.jpg"
    em = load_img_path(em_path) if em_path.exists() else None
    imgs = [("auth R", save_thumb(co_auth, "Columbia/auth.jpg")),
            ("spliced T", save_thumb(co_tamp, "Columbia/splc.jpg"))]
    if em:
        imgs.append(("edgemask(4-color, lossy)", save_thumb(em, "Columbia/edge.jpg")))
    samples = [sample_row("Columbia sample", imgs, "edgemask is 4-color region/boundary JPG, not exact binary mask")]
    cards.append(card("Columbia", "Columbia 4-camera splicing (2006)",
                      ["extracted", "R183 / T180", "weak edgemask"],
                      "4 cameras; mostly indoor labs/desks/books; 183 auth +180 spliced TIFF; edgemask 2 variants/image; tar.bz2 duplicates.",
                      samples,
                      "Historical used70; remaining auth148/splc145; auth-splc base relationship not documented."))

    # 9 Korus
    kz = zipfile.ZipFile(DS / "Korus/Korus.zip")
    kn = [n for n in kz.namelist() if not n.endswith("/")]
    kp = [n for n in kn if "/pristine/" in n and n.endswith(".TIF")][0]
    stem = os.path.basename(kp)[:-4]
    kt = next(n for n in kn if "/tampered-realistic/" in n and os.path.basename(n)[:-4] == stem)
    kg = next(n for n in kn if "/ground-truth/" in n and os.path.basename(n)[:-4].upper() == stem.upper())
    im_p = load_img_bytes(kz.read(kp)); im_t = load_img_bytes(kz.read(kt))
    im_g = load_img_bytes(kz.read(kg))
    samples = [sample_row(f"Korus {stem}", [
        ("pristine R", save_thumb(im_p, "Korus/pristine.jpg")),
        ("tampered T", save_thumb(im_t, "Korus/tampered.jpg")),
        ("3-level GT mask", save_thumb(im_g, "Korus/gt.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(im_g.convert("L")), im_t), "Korus/overlay.jpg")),
    ], "TIFF 1920x1080; GT PNG values 0/128/255; 220 pairs 4 cameras x55")]
    cards.append(card("Korus", "Korus Realistic Tampering v2.0 (2016)",
                      ["zip verified SHA", "220 pairs", "3-level pixel mask"],
                      "220 pristine +220 tampered +220 ground truth; SHA256 matched; 12 RAISE stems overlap Synthbuster real_RAISE_1k.",
                      samples, "Download logs resume/failure but final VERIFIED + SHA matched."))

    # 10 IMD2020
    iz = zipfile.ZipFile(DS / "IMD2020/IMD2020.zip")
    ifiles = [n for n in iz.namelist() if not n.endswith("/")]
    iorig = [n for n in ifiles if n.endswith("_orig.jpg")]
    folder = iorig[0].split("/")[0]
    iorig_name = iorig[0]
    iedits = [n for n in ifiles if n.startswith(folder + "/") and n not in (iorig_name,) and not n.endswith("_mask.png") and os.path.splitext(n)[1].lower() in (".jpg", ".png")]
    iedit = iedits[0]
    imask = next(n for n in ifiles if n.startswith(folder + "/") and os.path.basename(n).startswith(os.path.basename(iedit).rsplit(".", 1)[0]) and n.endswith("_mask.png"))
    im_o = load_img_bytes(iz.read(iorig_name)); im_e = load_img_bytes(iz.read(iedit))
    mb = iz.read(imask); im_m = load_img_bytes(mb)
    samples = [sample_row(f"IMD2020 folder {folder}", [
        ("original R", save_thumb(im_o, "IMD2020/orig.jpg")),
        ("edited T", save_thumb(im_e, "IMD2020/edit.jpg")),
        ("mask", save_thumb(im_m.convert("RGB"), "IMD2020/mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(im_m.convert("L")), im_e), "IMD2020/overlay.jpg")),
    ], "414 originals; 2010 edits each mask; 1 original can have multiple edits")]
    cards.append(card("IMD2020", "IMD2020 realistic web tampering",
                      ["zip not extracted", "414 orig / 2010 T", "pixel mask"],
                      "Real web-tampered archive: 414 originals, 1972 *_0 edits +38 *_fake edits, 2010 masks; all paired.",
                      samples,
                      "No scaled training copy observed in local archive; choose distinct original folder across R/T."))

    # 11 CoCoGlide
    rows = list(csv.DictReader(open(DS / "CoCoGlide/pairs.csv", encoding="utf-8")))
    samples = []
    for r in rows[:2]:
        rr = load_img_path(DS / "CoCoGlide" / r["real"])
        ff = load_img_path(DS / "CoCoGlide" / r["fake"])
        mm = load_img_path(DS / "CoCoGlide" / r["mask"])
        samples.append(sample_row(f"CoCoGlide id {r['id']}", [
            ("real R", save_thumb(rr, f"CoCoGlide/{r['id']}_real.jpg")),
            ("GLIDE T", save_thumb(ff, f"CoCoGlide/{r['id']}_fake.jpg")),
            ("mask", save_thumb(mm, f"CoCoGlide/{r['id']}_mask.jpg")),
            ("overlay", save_thumb(mask_hot(np.array(mm.convert("L")), ff), f"CoCoGlide/{r['id']}_overlay.jpg")),
        ]))
    cards.append(card("CoCoGlide", "CoCoGlide (COCO val2017 + GLIDE inpainting)",
                      ["extracted", "512 pairs", "pixel mask"],
                      "512 COCO val2017 real +512 GLIDE edited +512 masks; pairing CSV; 73 COCO categories from filenames; unseen historically.",
                      samples, "Target: 50R+30T standard + unseen T/R substitutions; zip duplicate not extra."))

    # 12 OpenForensics
    oz = zipfile.ZipFile(DS / "OpenForensics/Val.zip")
    poly = J(DS / "OpenForensics/Val_poly.json")
    id2f = {i["id"]: os.path.basename(i["file_name"]) for i in poly["images"]}
    anns = {}
    for a in poly["annotations"]:
        anns.setdefault(a["image_id"], []).append(a)
    fake_ids = [i for i in anns if any(a["category_id"] == 1 for a in anns[i])][:1]
    real_ids = [i for i in anns if all(a["category_id"] == 0 for a in anns[i])][:1]
    samples = []
    for ids, lab in [(fake_ids, "fake face(s)"), (real_ids, "real-only")]:
        if not ids:
            continue
        iid = ids[0]
        fn = id2f[iid]
        member = next(n for n in oz.namelist() if n.endswith(fn))
        im = load_img_bytes(oz.read(member))
        im2 = im.copy()
        dr = ImageDraw.Draw(im2)
        for a in anns[iid]:
            col = (255, 60, 40) if a["category_id"] == 1 else (40, 200, 60)
            for seg in a.get("segmentation", []):
                pts = [(seg[k], seg[k + 1]) for k in range(0, len(seg) - 1, 2)]
                if len(pts) >= 3:
                    dr.polygon(pts, outline=col)
            x, y, w, h = a["bbox"]
            dr.rectangle([x, y, x + w, y + h], outline=col, width=3)
        samples.append(sample_row(f"OpenForensics Val {fn} ({lab})", [
            ("image", save_thumb(im, f"OpenForensics/{fn}_im.jpg")),
            ("polygon/bbox overlay", save_thumb(im2, f"OpenForensics/{fn}_poly.jpg")),
        ], "red=fake face polygon, green=real face; mask requires rasterization"))
    cards.append(card("OpenForensics", "OpenForensics Val (face forgery, 2021)",
                      ["Val.zip + polygon JSON", "7299 T / 9 Real-only", "polygon/bbox mask"],
                      "7308 Val JPG; 15345 face annotations (Fake10563/Real4782); 7299 images with fake face; only 9 Real-only.",
                      samples, "No binary mask PNG; rasterize COCO polygons; image-level label fake if any fake face."))

    # 13 FFHQ-FM GAN
    gh_rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_v0.csv", encoding="utf-8-sig")))
    gz = zipfile.ZipFile(DS / "FFHQ-FM/test_jpg.zip")
    samples = []
    for r in [next(x for x in gh_rows if x["IS_MANIPULATED"] == "1"),
              next(x for x in gh_rows if x["IS_MANIPULATED"] == "0")]:
        im = load_img_bytes(gz.read(r["PATH"]))
        if r["IS_MANIPULATED"] == "1":
            mp = r["PATH"].rsplit("/", 1)[0] + "/" + r["EDIT_MASK"]
            mb = gz.read(mp)
            mim = load_img_bytes(mb)
            samples.append(sample_row(f"GAN {r['FILENAME']} ({r['EDIT_NAME']}) T", [
                ("edited T", save_thumb(im, f"FFHQ-GAN/{r['FILENAME']}_edit.jpg")),
                ("mask", save_thumb(mim, f"FFHQ-GAN/{r['FILENAME']}_mask.jpg")),
                ("overlay", save_thumb(mask_hot(np.array(mim.convert("L")), im), f"FFHQ-GAN/{r['FILENAME']}_overlay.jpg")),
            ]))
        else:
            samples.append(sample_row(f"GAN {r['FILENAME']} pristine R", [
                ("pristine R", save_thumb(im, f"FFHQ-GAN/{r['FILENAME']}_pristine.jpg"))]))
    cards.append(card("FFHQ-FM-GAN", "FFHQ-FM GAN face manipulation (2022)",
                      ["zip not extracted", "652 T +750 R", "pixel masks (T only)"],
                      "1402 images: 652 GAN attribute-edited (female/male/smile/age etc) with masks +750 pristine FFHQ real faces without mask.",
                      samples, "High-res originals; pristine masks absent; 354 FFHQ IDs shared with Diffusion."))

    # 14 FFHQ-FM Diffusion
    gm_rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_dm_v0.csv", encoding="utf-8-sig")))
    dz = zipfile.ZipFile(DS / "FFHQ-FM/test_jpg_dm.zip")
    samples = []
    for r in [next(x for x in gm_rows if x["IS_MANIPULATED"] == "1"),
              next(x for x in gm_rows if x["IS_MANIPULATED"] == "0")]:
        path = "test_jpg_dm/" + r["FILENAME"]
        maskp = "test_jpg_dm/" + r["EDIT_MASK"]
        im = load_img_bytes(dz.read(path)); mb = dz.read(maskp)
        mim = load_img_bytes(mb)
        if r["IS_MANIPULATED"] == "1":
            samples.append(sample_row(f"Diffusion {r['FILENAME']} T", [
                ("edited T", save_thumb(im, f"FFHQ-DM/{r['FILENAME']}_edit.jpg")),
                ("mask", save_thumb(mim, f"FFHQ-DM/{r['FILENAME']}_mask.jpg")),
                ("overlay", save_thumb(mask_hot(np.array(mim.convert("L")), im), f"FFHQ-DM/{r['FILENAME']}_overlay.jpg")),
            ]))
        else:
            samples.append(sample_row(f"Diffusion {r['FILENAME']} pristine R", [
                ("pristine R", save_thumb(im, f"FFHQ-DM/{r['FILENAME']}_pristine.jpg")),
                ("zero mask", save_thumb(mim, f"FFHQ-DM/{r['FILENAME']}_zero.jpg")),
            ]))
    cards.append(card("FFHQ-FM-Diffusion", "FFHQ-FM Diffusion face manipulation (2022)",
                      ["zip not extracted", "200 T +200 R", "pixel masks incl zero"],
                      "400 images: 200 Diffusion-edited +200 pristine with masks; pristine masks all zero.",
                      samples, "Leading zero REF_FILENAME ids normalized; 354 FFHQ IDs shared with GAN."))

    # 15 CORD
    df = pl.read_parquet(DS / "CORD/test-00000-of-00001-9c204eb3f4e11791.parquet").head(3)
    samples = []
    for i, row in enumerate(df.iter_rows(named=True)):
        im = load_img_bytes(row["image"]["bytes"])
        gt = row["ground_truth"]
        samples.append(sample_row(f"CORD receipt #{i} (observation only)", [
            ("receipt (no tamper truth)", save_thumb(im, f"CORD/receipt_{i}.jpg"))], str(gt)[:160]))
    cards.append(card("CORD", "CORD receipts (observation only)",
                      ["parquet", "100 R receipts", "no tamper truth/mask"],
                      "100 receipt images + OCR ground_truth only; no tamper labels; MUST NOT enter formal accuracy, observation candidate only.",
                      samples, "Source: naver-clova-ix/cord-v2 test parquet."))

    # 16 DocTamper
    env = lmdb.open(str(DS / "DocTamper/FCD/data.mdb"), readonly=True,
                    lock=False, subdir=False, max_dbs=20)
    with env.begin() as txn:
        ib = txn.get(b"image-000000000")
        mb = txn.get(b"label-000000000")
    env.close()
    im = load_img_bytes(ib); mim = load_img_bytes(mb)
    samples = [sample_row("DocTamper FCD #0 (T)", [
        ("forged document T", save_thumb(im, "DocTamper/fcd_0.jpg")),
        ("mask 512x512", save_thumb(mim.convert("RGB"), "DocTamper/fcd_0_mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(mim.convert("L")), im), "DocTamper/fcd_0_overlay.jpg")),
    ], "FCD/SCD/Testing all masked; 50,000/50,000 nonzero masks; no authentic class")]
    cards.append(card("DocTamper", "DocTamper LMDB (FCD/SCD/Testing)",
                      ["LMDB not extracted", "50,000 T / 0 R", "512x512 pixel masks"],
                      "FCD2000 + SCD18000 + Testing30000 image-mask pairs; all 50000 masks nonzero (full scan); no authentic images stored.",
                      samples, "Needs LMDB streaming; mask 512x512 binary; all zero masks count."))

    # 17 AIForge
    az = zipfile.ZipFile(DS / "AIForge/AIForge-Doc-v2.0.2.zip")
    with az.open("AIForge-Doc-v2.0.2/metadata.jsonl") as fh:
        first = json.loads(fh.readline())
    img = load_img_bytes(az.read("AIForge-Doc-v2.0.2/" + first["image"]))
    auth = load_img_bytes(az.read("AIForge-Doc-v2.0.2/" + first["image"].replace("/images/", "/authentic/")))
    mask = load_img_bytes(az.read("AIForge-Doc-v2.0.2/" + first["mask"]))
    samples = [sample_row(f"AIForge test {first['spec_id']} ({first['source_dataset']}/{first['field_name']})", [
        ("authentic R", save_thumb(auth, "AIForge/auth.jpg")),
        ("GPT-Image-2 forged T", save_thumb(img, "AIForge/forged.jpg")),
        ("mask", save_thumb(mask, "AIForge/mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(mask.convert("L")), img), "AIForge/overlay.jpg")),
    ], "paired authentic/forged/mask; pixel mask; doc text edit")]
    cards.append(card("AIForge-Doc-v2", "AIForge-Doc v2.0.2 (GPT-Image-2 document forgeries)",
                      ["zip not extracted", "3066 R +3066 T pairs", "pixel mask"],
                      "3066 authentic +3066 forged +3066 masks; train2453/test613; CORD/WildReceipt/SROIE/xfund; 6 duplicate training pages flagged.",
                      samples, "Paired document benchmark; masks binary; page_group duplicate guard."))

    # 18 FakeFlickr
    ff_root = DS / "FakeFlickr"
    rows = list(csv.DictReader(open(ff_root / "pairs_real_rescaled-flux_1_dev-sd_3_5_large_flux_fill-sdxl_inpaint.csv", encoding="utf-8-sig")))
    # one real-base T row and one generated-base E row (same source_id distinct rows)
    r_real = next(r for r in rows if r["base"] == "real_rescaled" and r["editor"] == "flux_fill")
    r_e = next(r for r in rows if r["base"] == "flux_1_dev" and r["editor"] == "flux_fill")
    r_g = next(r for r in rows if r["base"] == "flux_1_dev" and False) if False else None
    samples = []
    # T real base
    real_member = "data/" + r_real["edit_tar"]
    # CSV paths data/xxx relative FakeFlickr; tar paths data/xxx
    def ff_get(tar_rel, member):
        p = ff_root / tar_rel
        return tar_bytes(p, member)
    t_im = load_img_bytes(ff_get(r_real["edit_tar"], r_real["edit_member"]))
    t_mask = load_img_bytes(ff_get(r_real["mask_tar"], r_real["mask_member"]))
    t_base = load_img_bytes(ff_get(r_real["base_tar"], r_real["base_member"]))
    samples.append(sample_row(f"FakeFlickr T {r_real['source_id']} real+flux_fill", [
        ("real_rescaled base R", save_thumb(t_base, "FakeFlickr/T_base.jpg")),
        ("edited T", save_thumb(t_im, "FakeFlickr/T_edit.jpg")),
        ("mask", save_thumb(t_mask.convert("RGB"), "FakeFlickr/T_mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(t_mask.convert("L")), t_im), "FakeFlickr/T_overlay.jpg")),
    ]))
    e_im = load_img_bytes(ff_get(r_e["edit_tar"], r_e["edit_member"]))
    e_mask = load_img_bytes(ff_get(r_e["mask_tar"], r_e["mask_member"]))
    e_base = load_img_bytes(ff_get(r_e["base_tar"], r_e["base_member"]))
    samples.append(sample_row(f"FakeFlickr E {r_e['source_id']} flux_1_dev+flux_fill", [
        ("generated base flux_1_dev", save_thumb(e_base, "FakeFlickr/E_base.jpg")),
        ("recursive edit E", save_thumb(e_im, "FakeFlickr/E_edit.jpg")),
        ("mask", save_thumb(e_mask.convert("RGB"), "FakeFlickr/E_mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(e_mask.convert("L")), e_im), "FakeFlickr/E_overlay.jpg")),
    ]))
    # G pure generated base flux_1_dev
    g_member = r_e["base_member"]
    g_bytes = tar_bytes(ff_root / r_e["base_tar"], g_member)
    if g_member.lower().endswith(".webp"):
        g_im = load_img_bytes(g_bytes)
        samples.append(sample_row(f"FakeFlickr G {r_e['source_id']} flux_1_dev", [
            ("pure AI G base", save_thumb(g_im, "FakeFlickr/G_flux.jpg"))]))
    cards.append(card("FakeFlickr", "FakeFlickr (real + generated bases + recursive inpainting)",
                      ["23 TAR not extracted", "R915/G1830/T1830/E3660 (isolated)", "pixel masks"],
                      "1000 source groups /6000 rows /10000 images /3000 masks; flux_1_dev & sd_3_5_large bases (G), real base T, generated-base E 4 variants; all CSV refs verified in tars.",
                      samples, "Source groups shared across R/G/T/E; 915 unused source groups; masks 3000 shared 2 editors/base."))

    # 19 EditBench
    em = J(ROOT / "sft_data/editbench_generated_20261130/manifest.json")
    s = em["samples"][0]
    ref = load_img_path(ROOT / s["raw_reference_path"])
    ed = load_img_path(ROOT / s["raw_edited_path"])
    mk = load_img_path(ROOT / s["raw_mask_path"])
    samples = [sample_row(f"EditBench {s['sample_id']} (generated base + Imagen Editor)", [
        ("reference_generated (G base)", save_thumb(ref, "EditBench/ref.jpg")),
        ("edited E", save_thumb(ed, "EditBench/edit.jpg")),
        ("mask", save_thumb(mk, "EditBench/mask.jpg")),
        ("overlay", save_thumb(mask_hot(np.array(mk.convert("L")), ed), "EditBench/overlay.jpg")),
    ])]
    cards.append(card("EditBench-generated", "EditBench generated subset (120 pairs)",
                      ["extracted", "60 isolated pairs", "request pixel mask"],
                      "120 pairs reference_generated + Imagen Editor edited + mask; dev20/holdout100; 40 writing/40 common/40 uncommon; historical used60 sources; remaining60.",
                      samples, "Local only generated subset, not full natural EditBench; raw PNG outside git; 60 isolated pairs = 60 E + 60 G references (same source cannot be both)."))

    # 20 MNW
    mm = J(DS / "mnw_div2k/manifest.json")["samples"]
    reals = [s for s in mm if s.get("label") == "Real"][:1]
    fakes = [s for s in mm if s.get("label") == "Fake"][:2]
    samples = []
    for s in reals + fakes:
        im = load_img_path(DS / "mnw_div2k" / s["path"])
        samples.append(sample_row(f"MNW {s['group']} ({s['label']})", [
            (f"{s['group']} {s['label']}", save_thumb(im, f"MNW/{len(samples)}_{os.path.basename(s['path'])}.jpg"))]))
    cards.append(card("MNW", "MNW (4 generators + DIV2K real)",
                      ["extracted", "100 R /1000 G", "no mask"],
                      "1000 fake (Firefly/Seedream/Imagen4/Midjourney7 x250) +100 DIV2K real; q95 inputs derived; composite benchmark no paired truth.",
                      samples, "Historical used155 sources; remaining 55R/890G; support G/R diversity (seen dataset)."))

    # 21 missing datasets card
    cards.append(card("MISSING", "Missing target datasets (not on cloud)",
                      ["missing", "C/D/E actions"], "CASIA v1+, DSO-1, NIST16, TGIF, TGIF2, SynthWildX are not present locally; official URLs/substitutes in missing_datasets.csv.",
                      [], "See missing_datasets.csv: C public repo TGIF/TGIF2; D manual CASIA/DSO-1/NIST16/SynthWildX; E local substitutes."))

    # manifest
    manifest = {"schema": "benchmark2000_inventory_preview_14200_1/1",
                "created_at": NOW,
                "note": "Preview samples only; NOT formal/stratified selection. Raw images stay in dataset/; assets local not committed.",
                "datasets": cards}
    (PREV / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    # HTML
    css = """
body{font-family:-apple-system,Segoe UI,Noto Sans CJK SC,sans-serif;margin:0;background:#f4f5f7;color:#1c1e21}
header{position:sticky;top:0;background:#1b2838;color:#fff;padding:10px 18px;z-index:10}
header h1{font-size:17px;margin:0 0 4px}header .meta{font-size:12px;opacity:.85}
.container{padding:12px 16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(390px,1fr));gap:10px}
.card{background:#fff;border:1px solid #d9dde3;border-radius:8px;padding:10px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.card h2{font-size:14px;margin:0 0 5px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.badge{font-size:10px;background:#e8eef5;color:#24425f;border-radius:10px;padding:1px 6px}
.card p{font-size:11.5px;line-height:1.42;margin:4px 0;color:#39424e}
.samples{display:flex;flex-direction:column;gap:6px;margin-top:6px}
.srow{border-top:1px dashed #e3e6eb;padding-top:5px}
.slabel{font-size:11px;font-weight:600;color:#234;margin-bottom:3px}
.imgs{display:flex;gap:5px;flex-wrap:wrap}
.fig{display:flex;flex-direction:column;align-items:flex-start;width:120px}
.fig img{width:120px;height:95px;object-fit:contain;background:#eceff3;border:1px solid #dfe3e8;border-radius:3px}
.fig span{font-size:9.5px;color:#5b6470;max-width:120px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.note{font-size:10.5px;color:#6a737d;margin-top:5px}
a{color:#0b62b3}
"""
    parts = ["<!doctype html><html lang='zh'><head><meta charset='utf-8'><title>§14.200.1 Dataset Inventory Preview</title><style>" + css + "</style></head><body>",
             "<header><h1>§14.200.1 云端数据集库存预览（抽样，不是正式选样）</h1>"
             f"<div class='meta'>生成 {NOW} · 仅用于确认数据集内容/质量 · 正式配额与隔离见 <a href='../inventory.csv'>inventory.csv</a> / <a href='../quota_feasibility.csv'>quota_feasibility.csv</a> / <a href='../missing_datasets.csv'>missing_datasets.csv</a> · ZIP: <a href='../BENCHMARK2000_INVENTORY_PREVIEW_14200_1.zip'>下载预览 ZIP</a></div></header>",
             "<div class='container'>"]
    for c in cards:
        parts.append("<div class='card'>")
        parts.append(f"<h2>{c['title']} " + " ".join(f"<span class='badge'>{b}</span>" for b in c["badges"]) + "</h2>")
        parts.append(f"<p>{c['summary']}</p>")
        parts.append("<div class='samples'>")
        for s in c["samples"]:
            parts.append("<div class='srow'>")
            parts.append(f"<div class='slabel'>{s['label']}</div><div class='imgs'>")
            for im in s["images"]:
                parts.append(f"<div class='fig'><img src='{im['path']}' loading='lazy' alt='{im['role']}'><span title='{im['role']}'>{im['role']}</span></div>")
            parts.append("</div>")
            if s.get("caption"):
                parts.append(f"<div class='note'>{s['caption']}</div>")
            parts.append("</div>")
        parts.append("</div>")
        if c.get("notes"):
            parts.append(f"<div class='note'>{c['notes']}</div>")
        parts.append("</div>")
    parts.append("</div></body></html>")
    (PREV / "index.html").write_text("\n".join(parts), encoding="utf-8")
    # zip preview (HTML + assets)
    import shutil
    zip_path = EXP / "BENCHMARK2000_INVENTORY_PREVIEW_14200_1.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in [PREV / "index.html", PREV / "manifest.json"]:
            z.write(p, str(p.relative_to(EXP)))
        for dp, _, fs in os.walk(ASSETS):
            for f in fs:
                p = Path(dp) / f
                z.write(p, str(p.relative_to(EXP)))
    # save manifest copies under EXP root too? keep in preview
    print("preview cards", len(cards), "assets", sum(1 for _ in ASSETS.rglob("*.jpg")),
          "zip_mb", round(zip_path.stat().st_size / 1048576, 2))


if __name__ == "__main__":
    build()
