# §14.170 implementation snapshot

Canonical files live in the repository working tree on branch
`codex/deep-investigation-audit`:

- `state_machine/investigation_state.py` — read-only tracker/state fields
  (two targets, four observable states, evidence_sufficiency=unknown,
  candidate snapshots; historical prompt helpers retained but not called).
- `state_machine/abstention_reasons.py` — 10 reason codes, 5 upper
  categories, sub-reasons, objective evidence conditions, system
  occurred-vs-caused distinction.
- `state_machine/spatial_evidence_audit.py` — audit_only region roles,
  candidate ownership, requested-region measurements, bbox relations,
  semantic expansion, adoption/non-adoption findings.
- `state_machine/investigation_audit.py` — sequential replay of conversation /
  model_calls / evidence_chain into events, first verdict attempt, final
  state and abstention/spatial audit; offline `audit_from_trace`.
- `state_machine/controller.py` — integration after independent synthesis and
  before finalize_sft, wrapped in try/except; writes audit fields only into
  trace counters/metadata and the returned result dict beside final_verdict
  (final_verdict itself is not modified); never into prompts or decisions.
- `scripts/run_perf_14156.py` — copies audit fields into future records.
- `tests/test_investigation_audit_14170.py` — targeted unit tests.

Copies in `implementation/` are a frozen snapshot of the implementation at
the analysis commit and refreshed for the §14.171 attribution fix (feedback kinds, unified trigger, request status); the canonical modules remain in `state_machine/`.
The snapshot test is stored with a `.py.snapshot` suffix so pytest only
collects the canonical `tests/test_investigation_audit_14170.py` once.
`controller_and_record_integration.patch` records the integration diff.
