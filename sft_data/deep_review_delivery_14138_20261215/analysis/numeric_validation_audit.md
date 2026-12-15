# §14.138 数值引用校验审计

存储 evidence_check（C）与当前 ledger 对三组最终模型文本的离线复检。

```json
{
  "summary_by_arm": {
    "A_14_130": {
      "arm": "A_14_130",
      "stored_evidence_checks": 60,
      "stored_status_counts": {
        "pass": 52,
        "failed": 8
      },
      "stored_failed": 8,
      "correction_incomplete_counts": {
        "evidence_reference_failed": 8
      },
      "finding_kind_counts": {
        "offline.misattributed_field": 4,
        "stored.same_region_citation": 10,
        "after_correction.same_region_citation": 6,
        "stored.fabricated_value": 2,
        "after_correction.fabricated_value": 2,
        "stored.misattributed_value": 3,
        "after_correction.misattributed_value": 3,
        "offline.fabricated_value": 1,
        "offline.misattributed_value": 1,
        "offline.unsupported_rule_threshold": 2,
        "offline.direction_conflict": 3
      },
      "samples_with_offline_findings": 7,
      "offline_ledger_errors": 0,
      "final_text_has_legal_interval_0.6_0.8": 5,
      "false_interval_fabricated_value_samples": [],
      "final_text_has_invented_0.3_threshold": 0,
      "invented_threshold_missed_samples": []
    },
    "B_14_136": {
      "arm": "B_14_136",
      "stored_evidence_checks": 60,
      "stored_status_counts": {
        "pass": 53,
        "failed": 7
      },
      "stored_failed": 7,
      "correction_incomplete_counts": {
        "evidence_reference_failed": 7
      },
      "finding_kind_counts": {
        "offline.misattributed_field": 4,
        "stored.same_region_citation": 8,
        "after_correction.same_region_citation": 7,
        "stored.fabricated_value": 3,
        "after_correction.fabricated_value": 2,
        "offline.unsupported_rule_threshold": 3,
        "stored.misattributed_value": 3,
        "after_correction.misattributed_value": 3,
        "offline.fabricated_value": 1,
        "offline.misattributed_value": 1,
        "offline.direction_conflict": 3
      },
      "samples_with_offline_findings": 8,
      "offline_ledger_errors": 0,
      "final_text_has_legal_interval_0.6_0.8": 5,
      "false_interval_fabricated_value_samples": [],
      "final_text_has_invented_0.3_threshold": 1,
      "invented_threshold_missed_samples": []
    },
    "C_14_138": {
      "arm": "C_14_138",
      "stored_evidence_checks": 60,
      "stored_status_counts": {
        "pass": 58,
        "pass_after_correction": 2
      },
      "stored_failed": 0,
      "correction_incomplete_counts": {},
      "finding_kind_counts": {
        "offline.direction_conflict": 3,
        "stored.misattributed_value": 1,
        "stored.misattributed_field": 1
      },
      "samples_with_offline_findings": 1,
      "offline_ledger_errors": 0,
      "final_text_has_legal_interval_0.6_0.8": 2,
      "false_interval_fabricated_value_samples": [],
      "final_text_has_invented_0.3_threshold": 0,
      "invented_threshold_missed_samples": []
    }
  }
}
```
