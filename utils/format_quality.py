"""Output format quality diagnostics shared by clients/parser/controller.

§14.163: identify degenerate repetition in model responses (repeated
paragraphs, periodic sentences, repeated conclusion loops) so the existing
format-retry loop can give targeted instructions instead of a generic
"format error" that merely resamples the same loop.
"""
from __future__ import annotations

import re
from collections import Counter


def _periodic_tail_metrics(text: str, tail_chars: int = 900) -> dict:
    tail = (text or "")[-tail_chars:]
    best = {"unit_len": None, "repeats": 0, "cover_chars": 0, "unit": None}
    L = len(tail)
    # A loop often repeats a sentence/paragraph at the end of the output.
    for unit_len in range(6, min(181, L // 2 + 1)):
        unit = tail[-unit_len:]
        count = 0
        pos = L
        while pos - unit_len >= 0 and tail[pos - unit_len:pos] == unit:
            count += 1
            pos -= unit_len
            if count >= 60:
                break
        cover = count * unit_len
        if count >= 2 and cover > best["cover_chars"]:
            best = {"unit_len": unit_len, "repeats": count,
                    "cover_chars": cover, "unit": unit[:80]}
    return {
        "tail_chars": len(tail),
        "max_periodic_unit_len": best["unit_len"],
        "max_periodic_repeats": best["repeats"],
        "max_periodic_cover_chars": best["cover_chars"],
        "max_periodic_cover_ratio": round(
            best["cover_chars"] / max(1, len(tail)), 4),
        "periodic_unit_preview": best["unit"],
    }


def detect_degenerate_repetition(text: str) -> dict:
    """Return repetition diagnostics for one raw model output.

    The detector is deliberately conservative: normal long reasoning can
    restate a point, so a loop requires (a) repeated whole paragraphs, or
    (b) a periodic suffix repeated at least 3 times covering >=45% of the
    tail, or (c) heavy duplicated sentence content in the tail.
    """
    raw = text or ""
    paras = [p.strip() for p in re.split(r"\n{2,}", raw) if len(p.strip()) >= 20]
    pcounts = Counter(paras)
    duplicate_paragraphs = sum(c - 1 for c in pcounts.values() if c > 1)
    max_paragraph_repeat = max(pcounts.values()) if pcounts else 1
    para_chars = sum(len(x) for x in paras) or 1
    duplicate_para_chars = sum(len(x) * (c - 1) for x, c in pcounts.items() if c > 1)
    dup_para_ratio = round(duplicate_para_chars / para_chars, 4)

    tail = raw[-900:]
    segs = [s.strip() for s in re.split(r"[。！？\n]", tail) if len(s.strip()) >= 8]
    scounts = Counter(segs)
    duplicate_tail_segments = sum(c - 1 for c in scounts.values() if c > 1)
    seg_chars = sum(len(s) for s in segs) or 1
    dup_seg_chars = sum(len(s) * (c - 1) for s, c in scounts.items() if c > 1)
    dup_seg_ratio = round(dup_seg_chars / seg_chars, 4)

    periodic = _periodic_tail_metrics(raw)
    periodic_loop = (periodic["max_periodic_repeats"] >= 3
                     and periodic["max_periodic_cover_ratio"] >= 0.45)
    paragraph_loop = duplicate_paragraphs >= 2 or max_paragraph_repeat >= 3
    sentence_loop = duplicate_tail_segments >= 6 and dup_seg_ratio >= 0.45
    degenerate = bool(periodic_loop or paragraph_loop or sentence_loop)
    kinds = []
    if periodic_loop:
        kinds.append("periodic_tail")
    if paragraph_loop:
        kinds.append("repeated_paragraphs")
    if sentence_loop:
        kinds.append("duplicated_sentences")
    return {
        "degenerate": degenerate,
        "loop_kinds": kinds,
        "paragraphs_n": len(paras),
        "duplicate_paragraphs": duplicate_paragraphs,
        "max_paragraph_repeat": max_paragraph_repeat,
        "duplicate_paragraph_ratio": dup_para_ratio,
        "duplicate_tail_segments": duplicate_tail_segments,
        "tail_segment_count": len(segs),
        "duplicate_tail_segment_ratio": dup_seg_ratio,
        **periodic,
    }
