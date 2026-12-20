"""CPU tests for §14.161 runner command config and analyzer helpers."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from scripts.analyze_accel_14161 import (
    _classify_local_change, _parse_vllm_log_stats, local_metrics, spatial_metrics,
)
from scripts.run_14161_batches import (
    _baseline_batch_cmd, _server_namespace, _vllm_batch_cmd,
)


def test_driver_group_commands_match_locked_config(tmp_path):
    exp = tmp_path / "exp"
    samples = exp / "samples_batch1.json"
    out = exp / "B_vllm_c4/batch1"
    cmd = _vllm_batch_cmd(exp, "samples_batch1.json", out, "B", "B1",
                          "http://127.0.0.1:8000")
    s = " ".join(cmd)
    assert "--mode deep" in s
    assert "--concurrency 4" in s
    assert "--enable-prefix-caching" in s
    assert "--max-model-len 65536" in s
    assert "--max-num-batched-tokens 8192" in s
    assert "--mm-processor-cache-gb 4.0" in s
    assert "--gpu-memory-utilization 0.78" in s
    assert "--server-url http://127.0.0.1:8000" in s
    ccmd = _vllm_batch_cmd(exp, "samples_batch2.json", exp / "C_vllm_c6/batch2",
                           "C", "C2", "http://127.0.0.1:8001")
    cs = " ".join(ccmd)
    assert "--concurrency 6" in cs and "--max-num-seqs 6" in cs
    assert "--enable-prefix-caching" in cs
    acmd = " ".join(_baseline_batch_cmd(exp, "samples_batch1.json",
                                        exp / "A_serial/batch1", "A1"))
    assert "--runtime baseline" in acmd
    assert "--release-mode per_sample" in acmd
    assert "--prefix-cache" not in acmd
    ns = _server_namespace(4)
    assert ns.max_num_seqs == 4 and ns.max_model_len == 65536
    assert ns.enable_prefix_caching is True
    assert ns.max_num_batched_tokens == 8192
    assert ns.mm_processor_cache_gb == 4.0


def test_local_metrics_and_change_classes():
    assert _classify_local_change("Tampered", "Not tampered", "Tampered") == "correct_to_error"
    assert _classify_local_change("Uncertain", "Tampered", "Tampered") == "abstain_to_correct"
    per = {
        "e1": {"truth_local": "Tampered", "local": "Tampered", "record_present": True,
               "local_invalid": False, "overall_ok": True, "local_measured": True},
        "e2": {"truth_local": "Tampered", "local": "Uncertain", "record_present": True,
               "local_invalid": False, "overall_ok": True, "local_measured": True},
        "u1": {"truth_local": "Not tampered", "local": "Not tampered",
               "record_present": True, "local_invalid": False, "overall_ok": True,
               "local_measured": True},
        "u2": {"truth_local": "Not tampered", "local": "Tampered",
               "record_present": True, "local_invalid": False, "overall_ok": False,
               "local_measured": False},
    }
    m = local_metrics(per, list(per))
    assert m["local_tp"] == 1 and m["local_fp"] == 1 and m["edited_n"] == 2
    assert m["local_edited_abstain"] == 1
    assert m["local_correct"] == 2
    assert m["local_measure_coverage"] == 0.75
    assert m["local_correct_among_measured"] == 2
    assert m["both_correct"] == 2


def test_spatial_metrics_separates_tampered_and_uncertain(tmp_path):
    img = Image.new("RGB", (100, 100), (0, 0, 0))
    mask = Image.new("L", (100, 100), 0)
    for y in range(10, 30):
        for x in range(10, 30):
            mask.putpixel((x, y), 255)
    ip = tmp_path / "i.png"; mp = tmp_path / "m.png"
    img.save(ip); mask.save(mp)
    sample = {"sample_id": "s1", "path": str(ip), "mask_path": str(mp),
              "local_manipulation": "Tampered", "label": "Fake"}
    rec = {"sample_id": "s1", "local_manipulation": "Tampered",
           "suspicious_regions": [{"bbox": [100, 100, 300, 300]}]}
    # y0=100,x0=100,y1=300,x1=300 normalized overlaps truth box 10..30/100
    out = spatial_metrics([rec], [sample],
                          {"s1": {"local": "Tampered"}})
    assert out["edited_n"] == 1
    assert out["true_tampered_localization"]["with_region_n"] == 1
    assert out["true_tampered_localization"]["iou_bbox_mean_zero_imputed"] > 0.5
    # Uncertain retained candidate is tracked separately from true Tampered
    rec2 = {"sample_id": "s1", "local_manipulation": "Uncertain",
            "suspicious_regions": [{"bbox": [100, 100, 300, 300]}]}
    out2 = spatial_metrics([rec2], [sample], {"s1": {"local": "Uncertain"}})
    assert out2["true_tampered_localization"]["n"] == 0
    assert out2["uncertain_retained_edited"]["with_region_n"] == 1
    assert out2["unified_all_edited_iou_bbox_mean_zero_imputed"] > 0.5


def test_parse_vllm_log_stats(tmp_path):
    p = tmp_path / "vllm_server.log"
    p.write_text(
        'INFO Running: 4 reqs, Waiting: 1 reqs, GPU KV cache usage: 52.7%, '
        'Prefix cache hit rate: 75.5%\n'
        'INFO Running: 2 reqs, Waiting: 0 reqs, GPU KV cache usage: 20.0%, '
        'Prefix cache hit rate: 60.0%\n', encoding="utf-8")
    st = _parse_vllm_log_stats(p)
    assert st["n_periodic_lines"] == 2
    assert st["kv_cache_usage_pct_max"] == 52.7
    assert st["running_max"] == 4 and st["waiting_max"] == 1
