"""CPU tests for §14.160 prefix-cache multimodal-safe prefix helpers."""
from __future__ import annotations

import torch

from mllm.prefix_cache import image_blocks_from_inputs, safe_prefix_length


def _toy():
    # 2 text + 1 vision_start-like token then 4 image tokens then 1 text token
    ids = torch.tensor([[1, 2, 3, 9, 9, 9, 9, 4]])
    grid = torch.tensor([[1, 2, 8]])  # prod=16, merge=2 -> 16/4=4 tokens
    pv = torch.arange(16 * 2, dtype=torch.float32).reshape(16, 2)
    blocks = image_blocks_from_inputs(ids, grid, image_token_id=9,
                                      merge_size=2, pixel_values=pv)
    return ids, blocks, pv


def test_image_blocks_and_exact_prefix():
    ids, blocks, pv = _toy()
    assert len(blocks) == 1
    b = blocks[0]
    assert (b["start"], b["end"], b["tokens"], b["p0"], b["p1"]) == (3, 7, 4, 0, 16)
    same = safe_prefix_length(ids[0].tolist(), blocks, pv,
                              ids[0].tolist(), blocks, pv)
    assert same == 8


def test_safe_prefix_caps_at_changed_image_pixels():
    ids, blocks, pv = _toy()
    pv2 = pv.clone()
    pv2[3, 1] += 1.0
    # token ids are identical (all image placeholders are the same token id),
    # but pixel values differ -> must stop before the image block.
    safe = safe_prefix_length(ids[0].tolist(), blocks, pv,
                              ids[0].tolist(), blocks, pv2)
    assert safe == 3


def test_safe_prefix_caps_at_changed_image_grid():
    ids, blocks, pv = _toy()
    grid2 = torch.tensor([[1, 4, 4]])  # same token count (4), different grid
    blocks2 = image_blocks_from_inputs(ids, grid2, image_token_id=9,
                                       merge_size=2, pixel_values=pv)
    safe = safe_prefix_length(ids[0].tolist(), blocks, pv,
                              ids[0].tolist(), blocks2, pv)
    assert safe == 3


def test_safe_prefix_does_not_cut_inside_image_block():
    ids, blocks, pv = _toy()
    # new prompt shares only part of the image-token run then diverges
    new_ids = [1, 2, 3, 9, 9, 7, 7, 4]
    # build fake blocks for new prompt with token mismatch after position 5
    # (no validation needed here; function compares blocks only for covered prefix)
    safe = safe_prefix_length(ids[0].tolist(), blocks, pv,
                              new_ids, blocks, pv)
    assert safe == 3


def test_safe_prefix_handles_prefix_before_any_image():
    ids, blocks, pv = _toy()
    new_ids = [1, 2, 8, 8, 8, 8, 8, 8]
    safe = safe_prefix_length(ids[0].tolist(), blocks, pv,
                              new_ids, blocks, pv)
    assert safe == 2
