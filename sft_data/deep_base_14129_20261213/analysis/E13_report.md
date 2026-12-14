# §14.129 13 图匿名路径对照（A/B/C/D/E）

A 历史 §14.113.2；B 当前 GPU + 历史代码/路径；C 当前代码 + 历史路径；D §14.127 basename；E §14.129 匿名逻辑路径。13 图仅作路径诊断。

| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 2 | 71 | 1840.0 |
| B | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 2 | 71 | 1936.6 |
| C | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 2 | 70 | 1916.1 |
| D | 12/13 | 0 | 0 | 10 | 2/13 | 0.0 | 28 | 2 | 65 | 1646.1 |
| E | 11/13 | 2 | 1 | 3 | 7/13 | 0.2706 | 28 | 2 | 67 | 1902.5 |

## 逐图

| sample | 类别 | 真值 | A | B | C | D | E |
|---|---|---|---|---|---|---|---|
| `autosplice__44747__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Not tampered | Fake/Not tampered |
| `autosplice__67476__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Tampered |
| `columbia__canong3_canonxt_sub_15__authentic` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | Real/Not tampered |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | Fake/Tampered |
| `eb_gen_024_cat__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Tampered |
| `eb_gen_024_cat__original` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_110_gecko__original` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | Real/Not tampered |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | improved | Real/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Real/Not tampered | Real/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | improved | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | Real/Not tampered | Real/Not tampered |

## E 的首次分歧

- `autosplice__44747__edited`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `autosplice__67476__edited`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `columbia__canong3_canonxt_sub_15__authentic`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `columbia__canong3_kodakdcs330_sub_04__authentic`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `eb_gen_024_cat__edited`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `eb_gen_024_cat__original`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `eb_gen_110_gecko__original`：vs A call3/layout_or_regions；vs D call3/artifact_path_only；E 本地 layout / path_only
- `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `mnw__Real__DIV2K_valid_HR__0857__q95`：vs A call4/artifact_path_only；vs D call4/artifact_path_only；E 本地 path_only / path_only
- `mnw__Real__DIV2K_valid_HR__0824__q95`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only
- `mnw__Real__DIV2K_valid_HR__0858__q95`：vs A call3/artifact_path_only；vs D call3/artifact_path_only；E 本地 path_only / path_only

## 匿名路径审计

```json
{
  "schema": "deep_base_14129_path_audit/1",
  "runs": {
    "sft_data/deep_base_14129_20261213/E13": {
      "n_samples": 13,
      "evidence_tokens": 28,
      "anonymous_paths": 28,
      "mappings": 28,
      "hits": [],
      "path_count": 28,
      "ok": true
    }
  }
}
```

结论与全 60 图结果见 `conclusion.md` / `report.md`（待 60 图完成后补齐）。
