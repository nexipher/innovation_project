#!/usr/bin/env python3
"""Shared constants/utilities for §14.200.2 2000+200 selection."""
from __future__ import annotations

import collections
import csv
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
DS = ROOT / "dataset"
EXP = ROOT / "sft_data/benchmark2000_selection_14200_2_20261226"
OUT = DS / "benchmark2000_v1_candidate"
WORK = EXP / "work"
SEED = 20261226
NOW = datetime.now().astimezone().isoformat(timespec="seconds")

CONTENT_CLASSES = [
    "person_face",
    "document_text",
    "nature_animals_plants",
    "architecture_city_transport",
    "products_food_indoor",
    "activity_sports_news_complex",
]
CONTENT_LABELS = {
    "person_face": "人物、人脸",
    "document_text": "文档、票据、海报、场景文字",
    "nature_animals_plants": "风景、动物、植物",
    "architecture_city_transport": "建筑、城市、交通",
    "products_food_indoor": "商品、食物、室内物品",
    "activity_sports_news_complex": "活动、体育、新闻、复杂合成",
    "uncertain": "待审核/不确定",
}
ERA_BINS = ["2000-2009", "2010-2016", "2017-2021", "2022-2023", "2024-2026"]
DATASET_YEAR = {
    "GenImage": 2023,
    "Synthbuster": 2023,
    "RAISE": 2023,  # RAISE-1k used via Synthbuster; RAISE original released 2019,
    "Chameleon": 2024,
    "WildRF": 2024,
    "AIGI-Bench": 2025,
    "AutoSplice": 2023,
    "Columbia": 2006,
    "CASIA": 2009,
    "COVERAGE": 2016,
    "Korus": 2016,
    "IMD2020": 2020,
    "CoCoGlide": 2023,
    "OpenForensics": 2021,
    "FFHQ-FM-GAN": 2022,
    "FFHQ-FM-Diffusion": 2022,
    "CORD": 2019,
    "DocTamper": 2023,
    "AIForge-Doc-v2": 2026,
    "FakeFlickr": 2026,
    "EditBench": 2023,
    "MNW": 2025,
}
# Explicit convention: era uses the dataset first-public/release version year.
# RAISE-1k used through Synthbuster (2023 Synthbuster paper release; original
# RAISE released 2019).  We record the Synthbuster version year 2023 for the
# Synthbuster/RAISE pool; source dataset year is stored separately.
DATASET_YEAR["RAISE"] = 2023
DATASET_YEAR_BASIS = {
    "GenImage": "GenImage NeurIPS 2023 release (test subset local)",
    "Synthbuster": "Synthbuster paper/release 2023 (local 63-fake candidate subset)",
    "RAISE": "Used via Synthbuster/RAISE-1k 2023 release; RAISE-1k source pool year 2023 per §14.200.1",
    "Chameleon": "Chameleon arXiv 2406 (2024) / archive internal date 2024-12-24",
    "WildRF": "WildRF 2024 release (test-only local archive)",
    "AIGI-Bench": "AIGI-Bench 2025 release (local 112-image subset)",
    "AutoSplice": "AutoSplice CVPRW 2023",
    "Columbia": "Columbia 4-camera splicing 2006",
    "CASIA": "CASIA v1.0 2009",
    "COVERAGE": "COVERAGE 2016",
    "Korus": "Korus realistic tampering v2.0 1 Dec 2016 (archive readme)",
    "IMD2020": "IMD2020 release 2020",
    "CoCoGlide": "CoCoGlide 2023 (TruFor/GLIDE release)",
    "OpenForensics": "OpenForensics 2021 (ICCV)",
    "FFHQ-FM-GAN": "FFHQ-FM arXiv 2208.11776 (2022), GAN subset",
    "FFHQ-FM-Diffusion": "FFHQ-FM arXiv 2208.11776 (2022), Diffusion subset",
    "CORD": "CORD receipt dataset 2019 (observation only; not formal)",
    "DocTamper": "DocTamper CVPR 2023",
    "AIForge-Doc-v2": "AIForge-Doc-v2.0.2 dataset_info created 2026-04-28; archive v2.0.2 2026",
    "FakeFlickr": "FakeFlickr arXiv 2612.22133 (2026)",
    "EditBench": "EditBench CVPR 2023 (local generated subset)",
    "MNW": "MNW launched July 2025 (not used in formal quota)",
}
EDIT_METHOD_DATASET = {
    "GenImage": "diffusion_or_gan_full_generation",
    "Synthbuster": "full_generation",
    "Chameleon": "full_generation_vs_real_unknown_generator",
    "WildRF": "social_media_unknown_generation",
    "AIGI-Bench": "full_generation",
    "CASIA": "copy_move_or_splicing",
    "Columbia": "splicing",
    "COVERAGE": "copy_move_or_splicing",
    "Korus": "realistic_tampering_splice_insert_remove",
    "IMD2020": "web_image_tampering",
    "CoCoGlide": "glide_inpainting",
    "OpenForensics": "face_manipulation",
    "FFHQ-FM-GAN": "gan_face_attribute_edit",
    "FFHQ-FM-Diffusion": "diffusion_face_edit",
    "DocTamper": "document_text_tampering",
    "AIForge-Doc-v2": "gpt_image_document_edit",
    "FakeFlickr": "flux_or_sdxl_inpaint",
    "EditBench": "imagen_editor_inpaint",
    "AutoSplice": "text_prompt_splice",
}
HISTORICAL_UNSEEN_DATASETS = {
    "Synthbuster", "Synthbuster/RAISE-1k", "Chameleon", "WildRF", "AIGI-Bench",
    "Korus", "IMD2020", "CoCoGlide", "CASIA",
}
# Note: CASIA has no historical usage; CoCoGlide etc. were unseen in §14.200.1.
SEEN_BUT_NEW_SAMPLE_DATASETS = {
    "GenImage", "Columbia", "COVERAGE", "OpenForensics", "FFHQ-FM-GAN",
    "FFHQ-FM-Diffusion", "DocTamper", "AIForge-Doc-v2", "FakeFlickr",
    "EditBench", "AutoSplice",
}


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def csv_write(path, rows, fields=None):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with open(p, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def era_bin(year: int) -> str:
    if 2000 <= year <= 2009:
        return "2000-2009"
    if 2010 <= year <= 2016:
        return "2010-2016"
    if 2017 <= year <= 2021:
        return "2017-2021"
    if 2022 <= year <= 2023:
        return "2022-2023"
    if 2024 <= year <= 2026:
        return "2024-2026"
    raise ValueError(f"year out of range: {year}")


def load_history_usage():
    """Import §14.200.1 history scanner without executing its main()."""
    p = ROOT / "sft_data/benchmark2000_inventory_14200_1_20261226/scripts/inventory_benchmark2000_14200_1.py"
    spec = importlib.util.spec_from_file_location("inv14200_1", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.compute_history_usage()


def normalize_source_id(dataset: str, source_id: str) -> str:
    ds = str(dataset or "")
    sid = str(source_id or "")
    if ds == "GenImage":
        if sid.startswith("Real/"):
            return sid
        base = os.path.splitext(sid.split("/")[-1])[0]
        if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f-]{27,}", base):
            return "Real/" + base
        return base
    if ds == "Synthbuster":
        return os.path.splitext(sid.split("/")[-1])[0]
    if ds == "Chameleon":
        return os.path.splitext(sid.split("/")[-1])[0]
    if ds == "WildRF":
        return sid
    if ds == "AIGI-Bench":
        return sid
    if ds == "CASIA":
        return sid
    if ds == "Columbia":
        return os.path.splitext(sid.split("/")[-1])[0]
    if ds == "COVERAGE":
        return re.sub(r"\D", "", sid.split("/")[-1])
    if ds == "Korus":
        return os.path.splitext(sid.split("/")[-1])[0]
    if ds == "IMD2020":
        return sid.split("/")[0]
    if ds == "CoCoGlide":
        return re.sub(r"\D", "", sid.split("/")[-1])
    if ds == "OpenForensics":
        return os.path.splitext(sid.split("/")[-1])[0]
    if ds == "FFHQ-FM-GAN":
        s = sid.split("/")[-1]
        m = re.match(r"(\d+)", s)
        return str(int(m.group(1))) if m else s
    if ds == "FFHQ-FM-Diffusion":
        s = sid.split("/")[-1]
        m = re.match(r"(\d+)", s)
        return str(int(m.group(1))) if m else s
    if ds == "DocTamper":
        return sid
    if ds == "AIForge-Doc-v2":
        return sid
    if ds == "FakeFlickr":
        return sid
    if ds == "EditBench":
        return sid
    return sid


def make_id(prefix: str = "") -> str:
    return prefix


def content_label(code: str) -> str:
    return CONTENT_LABELS.get(code, code)


def status_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
