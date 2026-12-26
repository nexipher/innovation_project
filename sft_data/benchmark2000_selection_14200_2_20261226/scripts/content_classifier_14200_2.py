#!/usr/bin/env python3
"""Offline content pre-classifier for §14.200.2 (NOT an authentication model).

Classical colour/texture/Haar-face features + ExtraTrees trained on datasets
with reliable content metadata (CoCoGlide COCO class, EditBench prompts,
AIForge/DocTamper documents, FFHQ/OpenForensics faces).  Used only as an
automatic provisional content label for unlabeled pools; low-confidence labels
are flagged for human review in the workbench.
"""
from __future__ import annotations

import io
import pickle
import re
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from common_14200_2 import (CONTENT_CLASSES, EXP, WORK, jload, jwrite, sha256_bytes)

MODEL_PATH = WORK / "content_model.pkl"
MODEL_REPORT = EXP / "analysis/content_classifier_report.json"
_TL = threading.local()


def _face_cascade():
    c = getattr(_TL, "cascade", None)
    if c is None:
        c = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        _TL.cascade = c
    return c

COCO_NATURE = {
    "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear",
    "zebra", "giraffe", "potted plant",
}
COCO_ARCH = {
    "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck",
    "boat", "traffic light", "fire hydrant", "stop sign", "parking meter",
    "bench",
}
COCO_ACTIVITY = {
    "surfboard", "kite", "frisbee", "baseball bat", "skateboard",
    "snowboard", "baseball glove",
}
COCO_PRODUCTS = {
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl",
    "banana", "apple", "sandwich", "orange", "broccoli", "carrot",
    "hot dog", "pizza", "donut", "cake", "bed", "chair", "couch", "teddy bear",
    "hair drier", "toothbrush", "umbrella", "suitcase", "backpack",
    "handbag", "tie", "microwave", "oven", "toaster", "sink",
    "refrigerator", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "clock", "vase", "scissors",
}

ANIMAL_WORDS = {
    "cat", "dog", "bird", "horse", "monkey", "pig", "llama", "ostrich",
    "pangolin", "wombat", "octopus", "sloth", "gecko", "sawfish", "fish",
    "elephant", "zebra", "giraffe", "bear", "cow", "sheep", "rabbit",
    "duck", "chicken", "tiger", "lion", "frog", "turtle", "whale",
    "dolphin", "penguin", "owl", "fox", "deer", "insect", "butterfly",
    "plant", "flower", "tree", "forest", "mountain", "beach", "landscape",
    "garden", "cactus", "rose", "leaf",
}
DOC_WORDS = {
    "letter", "writing", "text", "word", "sign", "poster", "card",
    "document", "newspaper", "label", "book", "page", "receipt", "menu",
}
ARCH_WORDS = {
    "building", "house", "tower", "bridge", "road", "street", "city",
    "car", "bus", "truck", "train", "airplane", "boat", "ship", "bicycle",
    "motorcycle", "stadium", "castle", "church", "wall", "door", "window",
}
FACE_WORDS = {"person", "man", "woman", "face", "people", "child", "boy",
              "girl", "portrait"}
PRODUCT_WORDS = {
    "table", "chair", "couch", "sofa", "bed", "lamp", "vase", "bowl",
    "cup", "plate", "bottle", "food", "cake", "pizza", "fruit", "apple",
    "banana", "orange", "bread", "coffee", "tea", "clock", "phone",
    "laptop", "computer", "tv", "television", "toy", "umbrella",
    "suitcase", "backpack", "bag", "shoe", "hat", "shirt", "sculpture",
    "statue", "box", "basket", "microwave", "oven", "refrigerator",
    "toilet", "sink", "knife", "fork", "spoon", "scissors",
}
ACTIVITY_WORDS = {
    "sport", "game", "soccer", "football", "basketball", "baseball",
    "tennis", "surfing", "skateboard", "ski", "snowboard", "crowd",
    "concert", "parade", "market", "wedding", "dance", "race", "news",
}


def coco_content(cat: str):
    c = str(cat).strip().lower()
    if c in COCO_NATURE:
        return "nature_animals_plants"
    if c in COCO_ARCH:
        return "architecture_city_transport"
    if c in COCO_ACTIVITY:
        return "activity_sports_news_complex"
    if c in COCO_PRODUCTS:
        return "products_food_indoor"
    return None


def editbench_content(prompt: str, obj: str = "", object_type: str = "",
                      scene_type: str = ""):
    text = f" {prompt or ''} {obj or ''} ".lower()
    words = set(re.findall(r"[a-z]+", text))
    if object_type == "writing" or (words & DOC_WORDS):
        return "document_text"
    if words & FACE_WORDS:
        return "person_face"
    if words & ANIMAL_WORDS:
        return "nature_animals_plants"
    if words & ARCH_WORDS:
        return "architecture_city_transport"
    if words & ACTIVITY_WORDS:
        return "activity_sports_news_complex"
    if words & PRODUCT_WORDS:
        return "products_food_indoor"
    if scene_type == "outdoor":
        return "nature_animals_plants"
    if scene_type in ("indoor", "real", "painting"):
        return "products_food_indoor"
    return None


def casia_content(category: str):
    m = {
        "ani": "nature_animals_plants", "pla": "nature_animals_plants",
        "nat": "nature_animals_plants",
        "arc": "architecture_city_transport", "sec": "architecture_city_transport",
        "cha": "person_face",
        "art": "products_food_indoor", "txt": "products_food_indoor",
    }
    return m.get(str(category or "").lower())


def _extract_features_one(data: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        rgb = np.asarray(im)
    small = cv2.resize(rgb, (64, 64), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    H, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    feats = []
    hist_h = np.histogram(H, bins=18, range=(0, 180))[0].astype(np.float32)
    hist_s = np.histogram(S, bins=8, range=(0, 256))[0].astype(np.float32)
    hist_v = np.histogram(V, bins=8, range=(0, 256))[0].astype(np.float32)
    feats.extend((hist_h / 4096.0).tolist())
    feats.extend((hist_s / 4096.0).tolist())
    feats.extend((hist_v / 4096.0).tolist())
    # 4x4 grid RGB mean/std + saturation mean
    for gy in range(4):
        for gx in range(4):
            blk = rgb[gy * 16:(gy + 1) * 16, gx * 16:(gx + 1) * 16]
            feats.extend((blk.reshape(-1, 3).mean(axis=0) / 255.0).tolist())
            feats.append(float(blk.reshape(-1, 3).std() / 255.0))
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy_ = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy_ * gy_)
    ang = (np.arctan2(gy_, gx) + np.pi) / (2 * np.pi) * 8
    ori = np.clip(ang.astype(int), 0, 7)
    hog = np.histogram(ori.ravel(), bins=8, range=(0, 8),
                       weights=mag.ravel())[0].astype(np.float32)
    feats.extend((hog / max(hog.sum(), 1e-6)).tolist())
    feats.append(float(mag.mean() / 255.0))
    feats.append(float(mag.std() / 255.0))
    # semantic color fractions
    n = H.size
    white = float(((V > 225) & (S < 35)).sum() / n)
    dark = float((V < 55).sum() / n)
    green = float(((H > 30) & (H < 90) & (S > 45) & (V > 35)).sum() / n)
    blue = float(((H > 90) & (H < 135) & (S > 40)).sum() / n)
    skin = float((((H < 25) | (H > 165)) & (S > 30) & (S < 190)
                  & (V > 60) & (V < 250)).sum() / n)
    feats.extend([white, dark, green, blue, skin,
                  float(S.mean() / 255.0), float(S.std() / 255.0),
                  float(V.mean() / 255.0), float(V.std() / 255.0),
                  float(w / max(h, 1)), float(np.log(max(w * h, 1) / 1e5))])
    # Haar face features on max side <= 400
    try:
        sc = min(1.0, 400.0 / max(w, h))
        g = cv2.cvtColor(cv2.resize(rgb, (max(1, int(w * sc)),
                                         max(1, int(h * sc)))),
                         cv2.COLOR_RGB2GRAY)
        faces = _face_cascade().detectMultiScale(g, 1.15, 5, minSize=(24, 24))
        areas = [float(fw * fh) / max(g.shape[0] * g.shape[1], 1)
                 for fx, fy, fw, fh in faces]
        face_n = min(len(faces), 5) / 5.0
        face_area = max(areas) if areas else 0.0
        face_total = min(sum(areas), 1.0)
    except Exception:  # noqa: BLE001
        face_n, face_area, face_total = 0.0, 0.0, 0.0
    feats.extend([face_n, face_area, face_total])
    return np.asarray(feats, dtype=np.float32)


def extract_features_batch(bytes_list, workers=16):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=workers) as ex:
        arr = list(ex.map(_extract_features_one, bytes_list))
    return np.vstack(arr)


def train_model():
    """Train on labeled content metadata sources; returns report."""
    import csv
    from collections import Counter
    X, y, groups = [], [], []
    # 1 CoCoGlide real images
    with open(EXP.parent.parent / "dataset/CoCoGlide/pairs.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    import os
    root = EXP.parent.parent / "dataset/CoCoGlide"
    for r in rows:
        cat = r["real"].split("/")[-1].rsplit("_", 1)[0]
        c = coco_content(cat)
        if not c:
            continue
        b = (root / r["real"]).read_bytes()
        X.append(_extract_features_one(b))
        y.append(c)
        groups.append("CoCoGlide")
    # 2 EditBench generated reference images
    eb = EXP.parent.parent / "sft_data/editbench_generated_20261130"
    ann = {x["index"]: x for x in csv.DictReader(
        open(eb / "annotations_generated.csv", newline="", encoding="utf-8"))}
    for r in csv.DictReader(open(eb / "sources.csv", newline="", encoding="utf-8")):
        a = ann.get(str(r["annotation_index"]))
        if not a:
            continue
        c = editbench_content(a.get("prompt_full", ""), a.get("obj_1", ""),
                              r.get("object_type", ""), r.get("scene_type", ""))
        if not c:
            continue
        p = EXP.parent.parent / r["raw_reference_path"]
        if p.exists():
            X.append(_extract_features_one(p.read_bytes()))
            y.append(c)
            groups.append("EditBench")
    # 3 AIForge authentic sample 150
    import zipfile
    z = zipfile.ZipFile(EXP.parent.parent / "dataset/AIForge/AIForge-Doc-v2.0.2.zip")
    auth_names = sorted([n for n in z.namelist() if "/authentic/" in n and n.endswith(".png")])
    for n in auth_names[::max(1, len(auth_names) // 150)][:150]:
        X.append(_extract_features_one(z.read(n)))
        y.append("document_text")
        groups.append("AIForge")
    # 4 FFHQ-FM GAN pristine sample 100
    z2 = zipfile.ZipFile(EXP.parent.parent / "dataset/FFHQ-FM/test_jpg.zip")
    names2 = [n for n in z2.namelist() if "/test_jpg/" in n and n.endswith(".jpg")
              and "_" not in os.path.basename(n)[:-4]]
    for n in names2[::max(1, len(names2) // 100)][:100]:
        X.append(_extract_features_one(z2.read(n)))
        y.append("person_face")
        groups.append("FFHQ-GAN")
    # 5 OpenForensics sample 100
    z3 = zipfile.ZipFile(EXP.parent.parent / "dataset/OpenForensics/Val.zip")
    names3 = sorted([n for n in z3.namelist() if n.endswith(".jpg")])
    for n in names3[::max(1, len(names3) // 100)][:100]:
        X.append(_extract_features_one(z3.read(n)))
        y.append("person_face")
        groups.append("OpenForensics")
    X = np.vstack(X)
    from sklearn.ensemble import ExtraTreesClassifier
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    clf = ExtraTreesClassifier(n_estimators=350, class_weight="balanced",
                               random_state=20261226, n_jobs=-1,
                               min_samples_leaf=1, max_features="sqrt")
    cv = StratifiedKFold(5, shuffle=True, random_state=20261226)
    pred = cross_val_predict(clf, X, y, cv=cv, n_jobs=1)
    acc = float((np.asarray(pred) == np.asarray(y)).mean())
    per = {}
    for c in sorted(set(y)):
        idx = [i for i, v in enumerate(y) if v == c]
        per[c] = round(float(np.mean([pred[i] == c for i in idx])), 4)
    clf.fit(X, y)
    with open(MODEL_PATH, "wb") as fh:
        pickle.dump({"model": clf, "classes": list(clf.classes_),
                     "feature_version": 1}, fh)
    report = {
        "schema": "content_classifier_14200_2/1",
        "model": "ExtraTreesClassifier(n_estimators=350, class_weight=balanced)",
        "n_train": int(len(y)),
        "train_label_counts": dict(Counter(y)),
        "source_counts": dict(Counter(groups)),
        "feature_dim": int(X.shape[1]),
        "cross_val_accuracy": round(acc, 4),
        "per_class_recall_oof": per,
        "note": "Classical content pre-classifier; NOT authentication evidence. Exact metadata labels used where available; low-confidence automatic labels flagged for human review.",
    }
    jwrite(MODEL_REPORT, report)
    return report


_MODEL = None


def load_model():
    global _MODEL
    if _MODEL is None:
        with open(MODEL_PATH, "rb") as fh:
            _MODEL = pickle.load(fh)
    return _MODEL


def classify_bytes_batch(bytes_list, workers=16):
    if not bytes_list:
        return []
    m = load_model()
    X = extract_features_batch(bytes_list, workers=workers)
    probs = m["model"].predict_proba(X)
    classes = m["classes"]
    out = []
    for i, p in enumerate(probs):
        order = np.argsort(p)[::-1]
        j = int(order[0])
        cls = str(classes[j])
        conf = float(p[j])
        top2 = [(str(classes[int(k)]), round(float(p[int(k)]), 4)) for k in order[:3]]
        flags = []
        if conf < 0.45:
            flags.append("content_auto_low_confidence")
        if conf < 0.30:
            flags.append("content_auto_very_low_confidence")
        out.append({"content_class": cls, "content_confidence": round(conf, 4),
                    "content_source": "auto_cv_extra_trees_v1",
                    "content_flags": flags, "content_top3": top2})
    return out


def load_meta_for_content(dataset, source_id, meta):
    """Return exact metadata content class if available else None."""
    if dataset == "CoCoGlide":
        c = coco_content(meta.get("coco_category", ""))
        if c:
            return {"content_class": c, "content_confidence": 1.0,
                    "content_source": "metadata_coco_category",
                    "content_flags": []}
    if dataset == "EditBench":
        c = editbench_content(meta.get("prompt_full", ""), meta.get("obj_1", ""),
                              meta.get("object_type", ""), meta.get("scene_type", ""))
        if c:
            return {"content_class": c, "content_confidence": 0.95,
                    "content_source": "metadata_editbench_prompt",
                    "content_flags": []}
        return {"content_class": "products_food_indoor",
                "content_confidence": 0.4,
                "content_source": "fallback_editbench_scene",
                "content_flags": ["content_auto_low_confidence"]}
    if dataset in ("AIForge-Doc-v2", "DocTamper", "CORD"):
        return {"content_class": "document_text", "content_confidence": 1.0,
                "content_source": "metadata_dataset_domain_document",
                "content_flags": []}
    if dataset in ("OpenForensics", "FFHQ-FM-GAN", "FFHQ-FM-Diffusion"):
        return {"content_class": "person_face", "content_confidence": 1.0,
                "content_source": "metadata_dataset_domain_face",
                "content_flags": []}
    if dataset == "CASIA":
        c = casia_content(meta.get("category"))
        if c:
            return {"content_class": c, "content_confidence": 0.9,
                    "content_source": "metadata_casia_filename_category",
                    "content_flags": []}
    return None
